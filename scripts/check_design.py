#!/usr/bin/env python3
"""Export a fresh netlist and audit the Uni matrix, PCB pad nets and assembly data.

Uses Python's standard library and KiCad 10's kicad-cli. This checks logical
connectivity and placement data; use KiCad DRC separately for physical copper.
"""
from collections import Counter
import argparse
import csv
import json
from pathlib import Path
import re
import shutil
import subprocess
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]


def read_csv(path):
    with path.open(newline='') as stream:
        return list(csv.DictReader(stream))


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
    check(len(nodes) == 270, f'Expected 270 schematic pin nodes, found {len(nodes)}')
    check(len(root.findall('./nets/net')) == 85, 'Expected 85 nets')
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
    groups = {prefix: {k: v for k, v in mechanical_pads.items() if k[0].rstrip('0123456789') == prefix}
              for prefix in ('H', 'FID')}
    check(sum(map(len, groups.values())) == len(mechanical_pads), 'Unexpected board-only footprint on the carrier')
    check(len(groups['H']) == 6 and set(groups['H'].values()) == {'GND'}, 'Expected six grounded mounting pads')
    check(len(groups['FID']) == 3 and set(groups['FID'].values()) == {''}, 'Expected three netless assembly fiducials')
    # Bring-up / SWD test pads are schematic parts (TP1..TP7), so their nets come from the netlist.
    test_pads = {'TP1': 'GND', 'TP2': '+3V3', 'TP3': '+1V1', 'TP4': '+5V', 'TP5': 'reset',
                 'TP6': '/SWCLK', 'TP7': '/SWDIO'}
    check({k[0]: v for k, v in nodes.items() if k[0].startswith('TP')} == test_pads, 'Test pad nets differ')
    check(set(pads) == set(nodes), 'PCB and schematic pin sets differ')
    for key, name in nodes.items():
        check(pads.get(key) == name, f'{key}: PCB {pads.get(key)!r}, schematic {name!r}')
    firmware = json.loads((ROOT / 'Firmware/rp2040/uni_kb2040/keyboard.json').read_text())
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
    # U1 is the RP2040 QFN-56 itself; pad numbers follow the RP2040 datasheet pinout.
    pin_map = {'41': ('row0', 29), '30': ('row1', 19), '13': ('row2', 10),
               '40': ('col0', 28), '39': ('col1', 27), '38': ('col2', 26),
               '29': ('col3', 18), '31': ('col4', 20), '12': ('col5', 9),
               '11': ('col6', 8), '9': ('col7', 7), '8': ('col8', 6),
               '7': ('col9', 5), '6': ('col10', 4)}
    for pin, (name, gpio) in pin_map.items():
        check(nodes.get(('U1', pin)) == name, f'U1 pad {pin} must be {name} / GP{gpio}')
    def pins(ref, net):
        return {p for (r, p), n in nodes.items() if r == ref and n == net}
    # IOVDD 1/10/22/33/42/49, ADC_AVDD 43, VREG_IN 44, USB_VDD 48; DVDD 23/50 and VREG_VOUT 45; TESTEN 19 and EP 57
    check(pins('U1', '+3V3') == {'1', '10', '22', '33', '42', '43', '44', '48', '49'}, 'RP2040 3V3 supply pins differ')
    check(pins('U1', '+1V1') == {'23', '45', '50'}, 'RP2040 core supply pins differ')
    check(pins('U1', 'GND') == {'19', '57'}, 'RP2040 TESTEN / exposed-pad grounds differ')
    check(nodes.get(('U1', '20')) == nodes.get(('Y1', '1')) == '/XIN', 'Crystal XIN differs')
    check(nodes.get(('U1', '21')) == nodes.get(('R7', '1')) == '/XOUT', 'Crystal XOUT series resistor differs')
    check(nodes.get(('R7', '2')) == nodes.get(('Y1', '3')), 'Crystal XOUT side differs')
    qspi = {'51': '7', '52': '6', '53': '5', '54': '3', '55': '2', '56': '1'}  # RP2040 pad -> W25Q128 pin
    for pad, flash_pin in qspi.items():
        check(nodes.get(('U1', pad), '').startswith('/QSPI_') and nodes.get(('U1', pad)) == nodes.get(('U2', flash_pin)),
              f'QSPI U1 pad {pad} must reach U2 pin {flash_pin}')
    check(nodes.get(('U2', '8')) == '+3V3' and nodes.get(('U2', '4')) == 'GND', 'Flash supply differs')
    check(nodes.get(('U1', '46')) == '/RP_D-' and nodes.get(('U1', '47')) == '/RP_D+', 'RP2040 USB pads differ')
    check({nodes.get(('R4', '1')), nodes.get(('R4', '2'))} == {'/USB_D-', '/RP_D-'}
          and {nodes.get(('R3', '1')), nodes.get(('R3', '2'))} == {'/USB_D+', '/RP_D+'}, 'USB series resistors differ')
    check(pins('J1', '/USB_D+') == {'A6', 'B6'} and pins('J1', '/USB_D-') == {'A7', 'B7'}, 'USB-C data pins differ')
    check(pins('U4', '/USB_D+') == {'1', '6'} and pins('U4', '/USB_D-') == {'3', '4'}
          and nodes.get(('U4', '2')) == 'GND' and nodes.get(('U4', '5')) == 'VBUS', 'USB ESD array differs')
    check(pins('J1', 'VBUS') == {'A4', 'A9', 'B4', 'B9'} and pins('J1', 'GND') == {'A1', 'A12', 'B1', 'B12', 'SH'},
          'USB-C power pins differ')
    for cc, pad, res in (('/CC1', 'A5', 'R1'), ('/CC2', 'B5', 'R2')):
        check(nodes.get(('J1', pad)) == cc and len(pins(res, cc)) == len(pins(res, 'GND')) == 1,
              f'{cc} must have its 5.1k pull-down')
    check(nodes.get(('F1', '1')) == 'VBUS' and nodes.get(('F1', '2')) == '+5V', 'VBUS fuse differs')
    check(pins('U3', '+5V') == {'1', '3'} and nodes.get(('U3', '2')) == 'GND' and nodes.get(('U3', '5')) == '+3V3',
          'LDO connections differ')
    check(nodes.get(('SW1', '1')) == nodes.get(('U1', '26')) == 'reset', 'Reset switch must drive RUN (U1 pad 26)')
    check(nodes.get(('SW1', '2')) == 'GND', 'Reset switch must pull to GND')
    check({nodes.get(('R5', '1')), nodes.get(('R5', '2'))} == {'+3V3', 'reset'}, 'RUN pull-up differs')
    check(nodes.get(('R6', '1')) == '/QSPI_SS' and nodes.get(('R6', '2')) == nodes.get(('SW2', '1'))
          and nodes.get(('SW2', '2')) == 'GND', 'BOOTSEL switch must pull QSPI_SS low through R6')
    for pin in ('2', '3', '4', '5', '14', '15', '16', '17', '18', '27', '28', '32', '34', '35', '36', '37'):
        check(nodes.get(('U1', pin), '').startswith('unconnected-'), f'U1 pad {pin} should be unused')
    errors.extend(audit_assembly(ROOT / 'jlcpcb/assembly', footprints, root))
    pos = read_csv(ROOT / 'jlcpcb/assembly/POS-unisplit_orthosteno.csv')
    return {'passed': not errors, 'errors': errors, 'net_count': len(root.findall('./nets/net')),
            'logical_pin_count': len(nodes), 'switch_count': len(matrix), 'matrix': matrix,
            'gpio_map': pin_map, 'assembly_parts_checked': len(pos),
            'scope': 'Logical pad nets, approved part identities and assembly placement; not a DRC or physical build test.'}


def audit_assembly(folder, footprints=None, schematic=None):
    """Validate both source and final supplier files without losing duplicate rows."""
    errors = []
    def check(condition, message):
        if not condition:
            errors.append(message)
    approved = json.loads((ROOT / 'jlcpcb/assembly/approved-parts.json').read_text())
    expected = {ref: part for part in approved.values() for ref in part['references']}
    if footprints is None:
        footprints = {next(p[2] for p in children(fp, 'property') if p[1] == 'Reference'): fp
                      for fp in children(sexpr(ROOT / 'unisplit_orthosteno.kicad_pcb'), 'footprint')}
    bom = read_csv(folder / 'BOM-unisplit_orthosteno.csv')
    counts = Counter(ref.strip() for row in bom for ref in row['Designator'].split(','))
    check(counts == Counter({ref: 1 for ref in expected}), 'BOM must contain each approved reference exactly once')
    for row in bom:
        for ref in row['Designator'].split(','):
            ref = ref.strip()
            if ref not in expected:
                continue
            part = expected[ref]
            for field, value in [('LCSC', part['LCSC']), ('Footprint', part['footprint'].split(':')[-1]), ('Comment', part['value'])]:
                check(row.get(field) == value, f'{ref}: BOM {field} differs from approved part')
    pos = read_csv(folder / 'POS-unisplit_orthosteno.csv')
    check(Counter(row['Designator'] for row in pos) == Counter({ref: 1 for ref in expected}), 'Position file must contain each approved reference exactly once')
    components = {comp.get('ref'): comp for comp in schematic.findall('./components/comp')} if schematic is not None else {}
    for ref, part in expected.items():
        fp = footprints.get(ref)
        if fp is None:
            errors.append(f'{ref}: missing footprint')
            continue
        props = {x[1]: x[2] for x in children(fp, 'property')}
        check(fp[1] == part['footprint'], f'{ref}: PCB footprint differs from approved part')
        check(props.get('Value') == part['value'], f'{ref}: PCB value differs')
        for field in ('LCSC', 'MPN'):
            check(props.get(field) == part[field], f'{ref}: PCB {field} differs')
        if schematic is not None:
            comp = components.get(ref)
            if comp is None:
                errors.append(f'{ref}: missing schematic component')
            else:
                check(comp.findtext('footprint') == part['footprint'], f'{ref}: schematic footprint differs')
                fields = {f.get('name'): f.text for f in comp.findall('./fields/field')}
                for field in ('LCSC', 'MPN'):
                    check(fields.get(field) == part[field], f'{ref}: schematic {field} differs')
    for row in pos:
        ref = row['Designator']
        if ref not in expected or ref not in footprints:
            continue
        part, fp = expected[ref], footprints[ref]
        check(row.get('Package') == part['footprint'].split(':')[-1] and row.get('Val') == part['value'], f'{ref}: position part identity differs')
        at = first(fp, 'at')
        try:
            check(abs(float(at[1]) - float(row['Mid X'])) < 1e-5 and abs(float(at[2]) + float(row['Mid Y'])) < 1e-5, f'{ref}: assembly position differs')
            angle = float(at[3]) if len(at) > 3 else 0
            check(abs((angle - float(row['Rotation']) + 180) % 360 - 180) < 1e-5, f'{ref}: assembly rotation differs')
        except (ValueError, KeyError):
            errors.append(f'{ref}: malformed position coordinates')
        check(first(fp, 'layer') == ['layer', 'B.Cu'] and row['Layer'] == part['side'], f'{ref}: assembly side differs')
    return errors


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
