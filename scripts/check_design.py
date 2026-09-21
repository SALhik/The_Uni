#!/usr/bin/env python3
"""Export a fresh netlist and audit the Uni matrix, PCB pad nets and assembly data.

Uses Python's standard library and KiCad 10's kicad-cli. This checks logical
connectivity and placement data; use KiCad DRC separately for physical copper.
"""
import argparse
import csv
import json
from pathlib import Path
import re
import shutil
import subprocess
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]


def sexpr(path):
    tokens = re.findall(r'"(?:\\.|[^"\\])*"|[()]|[^\s()]+', path.read_text())
    stack, result = [], None
    for token in tokens:
        if token == '(':
            node = []
            if stack:
                stack[-1].append(node)
            stack.append(node)
        elif token == ')':
            result = stack.pop()
        else:
            stack[-1].append(json.loads(token) if token.startswith('"') else token)
    if stack or result is None:
        raise ValueError(f'Invalid s-expression: {path}')
    return result


def children(node, name):
    return [x for x in node if isinstance(x, list) and x and x[0] == name]


def first(node, name):
    return next(iter(children(node, name)), [])


def audit(netlist):
    errors = []
    def check(condition, message):
        if not condition:
            errors.append(message)
    root = ET.parse(netlist).getroot()
    nodes = {(n.get('ref'), n.get('pin')): net.get('name')
             for net in root.findall('./nets/net') for n in net.findall('node')}
    check(len(nodes) == 138, f'Expected 138 schematic pin nodes, found {len(nodes)}')
    check(len(root.findall('./nets/net')) == 50, 'Expected 50 nets')
    board = sexpr(ROOT / 'unisplit_orthosteno.kicad_pcb')
    footprints, pads, mechanical_pads = {}, {}, {}
    for fp in children(board, 'footprint'):
        props = {x[1]: x[2] for x in children(fp, 'property')}
        ref = props['Reference']
        check(ref not in footprints, f'Duplicate footprint reference: {ref}')
        footprints[ref] = fp
        for pad in children(fp, 'pad'):
            if not pad[1]:
                continue
            net = first(pad, 'net')
            key = (ref, pad[1])
            name = net[-1].replace('{slash}', '/') if net else ''
            if 'board_only' in first(fp, 'attr'):
                mechanical_pads[key] = name
                continue
            if key in pads:
                check(pads[key] == name, f'Inconsistent duplicated pad {key}')
            pads[key] = name
    check(len(mechanical_pads) == 6 and set(mechanical_pads.values()) == {'GND'}, 'Expected six grounded mounting pads')
    check(set(pads) == set(nodes), 'PCB and schematic pin sets differ')
    for key, name in nodes.items():
        check(pads.get(key) == name, f'{key}: PCB {pads.get(key)!r}, schematic {name!r}')
    firmware = json.loads((ROOT / 'Firmware/uni_kb2040/keyboard.json').read_text())
    check(firmware['processor'] == 'RP2040' and firmware['bootloader'] == 'rp2040', 'Firmware must target RP2040')
    check(firmware['diode_direction'] == 'COL2ROW', 'Firmware diode direction differs')
    expected_rows = ['GP29', 'GP19', 'GP10']
    expected_cols = ['GP28', 'GP27', 'GP26', 'GP18', 'GP20', 'GP9', 'GP8', 'GP7', 'GP6', 'GP5', 'GP4']
    check(firmware['matrix_pins'] == {'rows': expected_rows, 'cols': expected_cols}, 'Firmware GPIO map differs from PCB')
    expected_positions = [[r, c] for r in range(2) for c in range(11)] + [[2, c] for c in range(2, 8)]
    check([p['matrix'] for p in firmware['layouts']['LAYOUT']['layout']] == expected_positions, 'Firmware layout differs from 28-key matrix')
    matrix = []
    for i in range(1, 29):
        d, sw = f'D{i}', f'MX{i}'
        expected = (0, i - 1) if i <= 11 else (1, i - 12) if i <= 22 else (2, i - 21)
        row, col = nodes.get((d, '1')), nodes.get((sw, '1'))
        check((row, col) == (f'row{expected[0]}', f'col{expected[1]}'), f'{sw}: unexpected matrix position')
        check(nodes.get((d, '2')) == nodes.get((sw, '2')), f'{sw}: diode anode does not reach switch')
        matrix.append({'switch': sw, 'diode': d, 'row': row, 'column': col})
    check(len({(x['row'], x['column']) for x in matrix}) == 28, 'Matrix contains duplicate positions')
    pin_map = {'20': ('row0', 29), '14': ('row1', 19), '13': ('row2', 10),
               '19': ('col0', 28), '18': ('col1', 27), '17': ('col2', 26),
               '16': ('col3', 18), '15': ('col4', 20), '12': ('col5', 9),
               '11': ('col6', 8), '10': ('col7', 7), '9': ('col8', 6),
               '8': ('col9', 5), '7': ('col10', 4)}
    for pin, (name, gpio) in pin_map.items():
        check(nodes.get(('U1', pin)) == name, f'U1 pad {pin} must be {name} / GP{gpio}')
    check(nodes.get(('U1', '21')) == '+3V3', 'U1 pad 21 must be +3V3')
    check(all(nodes.get(('U1', pin)) == 'GND' for pin in ('3', '4', '23')), 'Module grounds differ')
    check(nodes.get(('SW1', '1')) == nodes.get(('U1', '22')) == 'reset', 'Reset signal differs')
    check(nodes.get(('SW1', '2')) == 'GND', 'Reset switch must pull to GND')
    for pin in ('1', '2', '5', '6', '24'):
        check(nodes.get(('U1', pin), '').startswith('unconnected-'), f'U1 pad {pin} should be unused')
    expected_assembly = {f'D{i}' for i in range(1, 29)} | {'SW1'}
    bom = list(csv.DictReader((ROOT / 'jlcpcb/assembly/BOM-unisplit_orthosteno.csv').open()))
    check({r.strip() for row in bom for r in row['Designator'].split(',')} == expected_assembly, 'BOM reference set differs')
    pos = list(csv.DictReader((ROOT / 'jlcpcb/assembly/POS-unisplit_orthosteno.csv').open()))
    check({row['Designator'] for row in pos} == expected_assembly and len(pos) == 29, 'Position reference set differs')
    for row in pos:
        fp = footprints[row['Designator']]
        at = first(fp, 'at')
        check(abs(float(at[1]) - float(row['Mid X'])) < 1e-5 and
              abs(float(at[2]) + float(row['Mid Y'])) < 1e-5,
              f"Assembly position differs: {row['Designator']}")
        angle = float(at[3]) if len(at) > 3 else 0
        check(abs((angle - float(row['Rotation']) + 180) % 360 - 180) < 1e-5,
              f"Assembly rotation differs: {row['Designator']}")
        check(first(fp, 'layer')[1] == 'B.Cu' and row['Layer'] == 'bottom', 'Assembly side differs')
    return {'passed': not errors, 'errors': errors, 'net_count': len(root.findall('./nets/net')),
            'logical_pin_count': len(nodes), 'switch_count': len(matrix), 'matrix': matrix,
            'gpio_map': pin_map, 'assembly_parts_checked': len(pos),
            'scope': 'Logical pad nets and assembly coordinates only; not a DRC or physical build test.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    default = shutil.which('kicad-cli') or '/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli'
    parser.add_argument('--kicad-cli', default=default)
    parser.add_argument('--output', type=Path, default=ROOT / 'build/checks')
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    netlist = args.output / 'netlist.xml'
    subprocess.run([args.kicad_cli, 'sch', 'export', 'netlist', '--format', 'kicadxml',
                    '-o', str(netlist), str(ROOT / 'unisplit_orthosteno.kicad_sch')], check=True)
    result = audit(netlist)
    (args.output / 'connectivity.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2))
    return 0 if result['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
