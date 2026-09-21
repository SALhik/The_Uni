#!/usr/bin/env python3
"""Check every board and export a traceable prototype fabrication package.

KiCad 10.0.6+ is recommended. Any ERC/DRC/parity or logical failure aborts
before fabrication exports. This cannot qualify physical assembly or vendor CAM.
"""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
LAYERS = 'F.Cu,B.Cu,F.Mask,B.Mask,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,Edge.Cuts'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--kicad-cli', default=shutil.which('kicad-cli') or '/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli')
    parser.add_argument('--output', type=Path, default=ROOT / 'jlcpcb/prototype')
    args = parser.parse_args()
    cli, output = args.kicad_cli, args.output.resolve()
    checks = ROOT / 'reports/fixes'
    checks.mkdir(parents=True, exist_ok=True)
    def run(*parts):
        subprocess.run([cli, *map(str, parts)], cwd=ROOT, check=True)
    main_board = ROOT / 'unisplit_orthosteno.kicad_pcb'
    run('sch', 'erc', '--format', 'json', '--exit-code-violations', '-o', checks / 'main-erc.json', main_board.with_suffix('.kicad_sch'))
    boards = [main_board, *sorted((ROOT / 'Case').rglob('*.kicad_pcb'))]
    for board in boards:
        name = 'main' if board == main_board else board.stem
        flags = ['--schematic-parity'] if board == main_board else []
        run('pcb', 'drc', '--refill-zones', '--save-board', '--all-track-errors', '--severity-all',
            '--format', 'json', '--exit-code-violations', *flags, '-o', checks / f'{name}-drc.json', board)
    subprocess.run([sys.executable, str(ROOT / 'scripts/check_design.py'), '--kicad-cli', cli, '--output', str(checks)], check=True, stdout=subprocess.DEVNULL)
    output.mkdir(parents=True, exist_ok=True)
    products = [main_board, ROOT/'Case/backplate/back-plate.kicad_pcb',
                ROOT/'Case/switchplate/MX-Choc/mx-choc-plate.kicad_pcb', ROOT/'Case/switchplate/Alps/alps-plate.kicad_pcb']
    for board in products:
        name = 'main' if board == main_board else board.stem
        folder = output / name
        folder.mkdir(exist_ok=True)
        run('pcb', 'export', 'gerbers', '--layers', LAYERS, '--exclude-value', '--subtract-soldermask', '-o', str(folder) + os.sep, board)
        run('pcb', 'export', 'drill', '--excellon-separate-th', '--excellon-oval-format', 'route',
            '--generate-report', '--report-path', folder / 'drill-report.txt', '-o', str(folder) + os.sep, board)
        if board != main_board:
            # KiCad includes NPTH drill circles on Edge.Cuts; adding F.Cu duplicates them.
            run('pcb', 'export', 'dxf', '--layers', 'Edge.Cuts', '--exclude-refdes', '--exclude-value',
                '--output-units', 'mm', '--mode-single', '-o', folder / f'{name}.dxf', board)
        with zipfile.ZipFile(output / f'{name}-gerbers.zip', 'w', zipfile.ZIP_DEFLATED) as z:
            for p in sorted(folder.iterdir()):
                if p.suffix.lower() in {'.gtl', '.gbl', '.gts', '.gbs', '.gtp', '.gbp', '.gto', '.gbo', '.gm1', '.gbr', '.drl', '.gbrjob'}:
                    z.write(p, p.name)
    run('pcb', 'export', 'pos', '--format', 'csv', '--units', 'mm', '--side', 'back', '--smd-only',
        '-o', output / 'kicad-positions.csv', main_board)
    # Use KiCad's coordinates and retain the supplier's expected column names.
    rows = list(csv.DictReader((output / 'kicad-positions.csv').open()))
    with (output / 'POS-unisplit_orthosteno.csv').open('w', newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(['Designator', 'Val', 'Package', 'Mid X', 'Mid Y', 'Rotation', 'Layer'])
        for row in rows:
            writer.writerow([row[k] for k in ['Ref', 'Val', 'Package', 'PosX', 'PosY', 'Rot', 'Side']])
    shutil.copy2(ROOT / 'jlcpcb/assembly/BOM-unisplit_orthosteno.csv', output)
    def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
    sources = [*boards, main_board.with_suffix('.kicad_sch'), main_board.with_suffix('.kicad_pro'), ROOT/'uni-symbols.kicad_sym', ROOT/'Firmware/uni_kb2040/keyboard.json', ROOT/'jlcpcb/assembly/BOM-unisplit_orthosteno.csv', ROOT/'scripts/export_fabrication.py', ROOT/'scripts/check_design.py', *sorted((ROOT/'uni-footprints.pretty').glob('*.kicad_mod'))]
    manifest = {'status': 'prototype; not hardware-tested', 'kicad_version': subprocess.check_output([cli, 'version'], text=True).strip(),
                'source_sha256': {str(p.relative_to(ROOT)): digest(p) for p in sources},
                'output_sha256': {str(p.relative_to(output)): digest(p) for p in sorted(output.rglob('*')) if p.is_file() and p.name != 'manifest.json'}}
    (output / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    print(f'Exported verified prototype package: {output}')


if __name__ == '__main__':
    main()
