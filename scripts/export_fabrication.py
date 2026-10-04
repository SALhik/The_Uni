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
import platform
import shutil
import subprocess
import sys
import zipfile
import tempfile
from check_design import audit_assembly, children, first, read_csv, sexpr
from check_manufacturing import audit_manufacturing

ROOT = Path(__file__).resolve().parents[1]
LAYERS = 'F.Cu,B.Cu,F.Mask,B.Mask,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,Edge.Cuts'


def git_provenance(root=ROOT):
    """Commit id, dirty-tree flag and a human tag/hash description for the working tree."""
    commit = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=root, text=True).strip()
    status = subprocess.run(['git', 'status', '--porcelain'], cwd=root, check=True, capture_output=True, text=True)
    describe = subprocess.run(['git', 'describe', '--tags', '--always', '--dirty'], cwd=root, capture_output=True, text=True)
    return {'commit': commit, 'dirty': bool(status.stdout.strip()),
            'describe': describe.stdout.strip() if describe.returncode == 0 else None}


def release_status(dirty, allow_dirty):
    """Decide whether a release package may be published, and its provenance label.

    Raises before any destructive step if the tree is dirty and --allow-dirty was not passed.
    """
    if dirty and not allow_dirty:
        raise ValueError('Refusing to publish a release package from a dirty working tree; pass --allow-dirty for a controlled engineering build.')
    return 'engineering: uncontrolled working tree' if dirty else 'controlled: clean working tree'


def publish_package(staged, destination):
    """Preserve the old package if publishing fails; staging shares its filesystem."""
    backup = staged.parent / 'previous-package'
    existed = destination.exists()
    if existed:
        destination.rename(backup)
    try:
        staged.rename(destination)
    except BaseException:
        if existed:
            backup.rename(destination)
        raise
    if existed:
        shutil.rmtree(backup)


def write_fixture_map(board, destination):
    """Pogo-fixture map for the board-only test pads and fiducials, in the position file's axes."""
    rows = []
    for fp in children(sexpr(board), 'footprint'):
        props = {x[1]: x[2] for x in children(fp, 'property')}
        ref = props['Reference']
        if ref.rstrip('0123456789') not in ('TP', 'FID'):
            continue
        at, pad = first(fp, 'at'), first(fp, 'pad')
        net = first(pad, 'net')
        size = first(pad, 'size')
        rows.append([ref, net[-1] if net else '', props['Value'], at[1], f'{-float(at[2]):g}',
                     size[1], size[2], 'bottom'])
    rows.sort(key=lambda r: (r[0].rstrip('0123456789'), int(r[0].lstrip('TPFID'))))
    with destination.open('w', newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(['Designator', 'Net', 'Label', 'Mid X', 'Mid Y', 'Pad X', 'Pad Y', 'Layer'])
        writer.writerows(rows)
    return len(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--kicad-cli', default=shutil.which('kicad-cli') or '/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli')
    parser.add_argument('--output', type=Path, default=ROOT / 'jlcpcb/prototype')
    parser.add_argument('--allow-dirty', action='store_true',
                         help='Publish from an uncommitted working tree as an engineering build instead of a controlled release.')
    args = parser.parse_args()
    cli, output = args.kicad_cli, args.output.resolve()
    destination = output
    if destination == ROOT or destination in ROOT.parents:
        raise ValueError('Output must not replace the project or its parent')
    if destination.exists() and not (destination / 'manifest.json').is_file():
        raise ValueError('Refusing to replace a directory without a fabrication manifest')
    provenance = git_provenance()
    release_state = release_status(provenance['dirty'], args.allow_dirty)  # aborts here, before any export, if disallowed-dirty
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
    manufacturing = audit_manufacturing()
    (checks / 'manufacturing.json').write_text(json.dumps(manufacturing, indent=2) + '\n')
    if not manufacturing['passed']:
        raise ValueError(manufacturing['errors'])
    destination.parent.mkdir(parents=True, exist_ok=True)
    def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
    # Sources are hashed here, after DRC's own --save-board rewrite has settled, and re-hashed
    # just before publishing: any edit landing during the export window aborts the release.
    sources = [*boards, main_board.with_suffix('.kicad_sch'), main_board.with_suffix('.kicad_pro'), ROOT/'uni-symbols.kicad_sym', ROOT/'Firmware/uni_kb2040/keyboard.json', ROOT/'jlcpcb/assembly/BOM-unisplit_orthosteno.csv', ROOT/'scripts/export_fabrication.py', ROOT/'scripts/check_design.py', ROOT/'scripts/check_manufacturing.py', ROOT/'jlcpcb/assembly/approved-parts.json', *sorted((ROOT/'uni-footprints.pretty').glob('*.kicad_mod'))]
    initial_source_sha256 = {str(p.relative_to(ROOT)): digest(p) for p in sources}
    with tempfile.TemporaryDirectory(prefix='.uni-fabrication-', dir=destination.parent) as staging:
        output = Path(staging) / 'package'
        output.mkdir()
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
        rows = read_csv(output / 'kicad-positions.csv')
        with (output / 'POS-unisplit_orthosteno.csv').open('w', newline='') as stream:
            writer = csv.writer(stream)
            writer.writerow(['Designator', 'Val', 'Package', 'Mid X', 'Mid Y', 'Rotation', 'Layer'])
            for row in rows:
                writer.writerow([row[k] for k in ['Ref', 'Val', 'Package', 'PosX', 'PosY', 'Rot', 'Side']])
        shutil.copy2(ROOT / 'jlcpcb/assembly/BOM-unisplit_orthosteno.csv', output)
        if write_fixture_map(main_board, output / 'test-fixture-map.csv') != 20:
            raise ValueError('Expected 17 test pads and 3 fiducials in the fixture map')
        errors = audit_assembly(output)
        if errors:
            raise ValueError(errors)
        final_source_sha256 = {str(p.relative_to(ROOT)): digest(p) for p in sources}
        if final_source_sha256 != initial_source_sha256:
            changed = sorted(k for k, v in final_source_sha256.items() if initial_source_sha256.get(k) != v)
            raise ValueError(f'Source files changed during export, refusing to publish: {changed}')
        manifest = {'release_status': release_state, 'status': 'prototype; not hardware-tested',
                    'git_commit': provenance['commit'], 'git_dirty': provenance['dirty'], 'git_describe': provenance['describe'],
                    'kicad_version': subprocess.check_output([cli, 'version'], text=True).strip(),
                    'python_version': platform.python_version(),
                    'export_script_sha256': digest(ROOT / 'scripts/export_fabrication.py'),
                    'source_sha256': final_source_sha256,
                    'output_sha256': {str(p.relative_to(output)): digest(p) for p in sorted(output.rglob('*')) if p.is_file() and p.name != 'manifest.json'}}
        (output / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
        # Swap a complete clean package; stale files cannot enter the new archives.
        publish_package(output, destination)
        print(f'Exported verified prototype package: {destination}')


if __name__ == '__main__':
    main()
