#!/usr/bin/env python3
"""Build and verify the three KB2040 variants using the pinned QMK checkout.

Requires qmk and arm-none-eabi tools on PATH. Run check_design.py separately
to compare the firmware pin configuration with the schematic and PCB.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import struct
import subprocess

ROOT = Path(__file__).resolve().parents[1]
FIRMWARE = ROOT / 'Firmware'
VARIANTS = ('default', 'hid', 'qwerty')


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def output(args, cwd=None):
    return subprocess.check_output(args, cwd=cwd, text=True).strip()


def keys(path):
    body = path.read_text().split('= LAYOUT(', 1)[1].split(')', 1)[0]
    return [key.replace('STN_', 'ST_') for key in re.findall(r'\b(?:STN|ST|KC)_[A-Z0-9]+\b', body)]


def check_uf2(path):
    data = path.read_bytes()
    require(len(data) > 0 and len(data) % 512 == 0, 'Invalid UF2 length')
    count = len(data) // 512
    for i in range(count):
        block = data[i * 512:(i + 1) * 512]
        magic0, magic1, flags, address, size, index, total, family = struct.unpack_from('<8I', block)
        require((magic0, magic1) == (0x0A324655, 0x9E5D5157), 'Bad UF2 magic')
        require(struct.unpack_from('<I', block, 508)[0] == 0x0AB16F30, 'Bad UF2 trailer')
        require(flags == 0x2000 and family == 0xE48BFF56, 'UF2 must target RP2040 flash')
        require((size, index, total) == (256, i, count), 'Invalid UF2 block sequence')
        require(address == 0x10000000 + 256 * i, 'Unexpected firmware flash address')
        require(address + size <= 0x10800000, 'Firmware exceeds KB2040 8 MiB flash')
    return {'sha256': digest(path), 'bytes': len(data), 'uf2_family': 'RP2040', 'blocks': count}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--qmk-dir', required=True, type=Path)
    args = parser.parse_args()
    qmk = args.qmk_dir.resolve()
    provenance = json.loads((FIRMWARE / 'upstream.json').read_text())
    require(output(['git', 'rev-parse', 'HEAD'], qmk) == provenance['qmk_commit'], 'Wrong QMK revision')
    subprocess.run(['git', 'diff', '--quiet', 'HEAD', '--'], cwd=qmk, check=True)
    # Only the libraries needed for these RP2040 builds must be initialized.
    submodules = {}
    for name in ('chibios', 'chibios-contrib', 'pico-sdk', 'printf'):
        rel = f'lib/{name}'
        expected = output(['git', 'ls-tree', 'HEAD', rel], qmk).split()[2]
        actual = output(['git', 'rev-parse', 'HEAD'], qmk / rel)
        require(actual == expected, f'Wrong {rel} revision')
        subprocess.run(['git', 'diff', '--quiet', 'HEAD', '--'], cwd=qmk / rel, check=True)
        submodules[rel] = actual
    upstream = qmk / 'keyboards/stenokeyboards/the_uni'
    for name, sha in provenance['upstream_source_sha256'].items():
        require(digest(upstream / name) == sha, f'Upstream source changed: {name}')
    local = FIRMWARE / 'uni_kb2040'
    for name in ('default', 'qwerty'):
        rel = f'keymaps/{name}/keymap.c'
        require(keys(local / rel) == keys(upstream / rel), f'{name} key assignments differ from upstream')
        require(len(keys(local / rel)) == 28, f'{name} must have 28 keys')
    require((local / 'keymaps/qwerty/keymap.c').read_bytes() == (upstream / 'keymaps/qwerty/keymap.c').read_bytes(), 'QWERTY source differs from upstream')
    require(keys(local / 'keymaps/hid/keymap.c') == keys(upstream / 'keymaps/default/keymap.c'), 'HID steno layout differs')
    require((local / 'config.h').read_bytes() == (upstream / 'rp_2040/config.h').read_bytes(), 'Recovery configuration differs')
    ours = json.loads((local / 'keyboard.json').read_text())
    theirs = json.loads((upstream / 'rp_2040/keyboard.json').read_text())
    for field in ('layouts', 'features', 'host', 'diode_direction', 'processor', 'bootloader'):
        require(ours[field] == theirs[field], f'Unexpected v4 configuration difference: {field}')
    target = qmk / 'keyboards/uni_kb2040'
    # Remove stale files only from this script's dedicated QMK build target.
    if target.exists():
        tracked = output(['git', 'ls-files', '--', 'keyboards/uni_kb2040'], qmk)
        require(not tracked, 'Refusing to overwrite a tracked QMK keyboard')
        shutil.rmtree(target)
    shutil.copytree(local, target)
    builds = FIRMWARE / 'builds'
    reports = ROOT / 'reports/firmware-comparison'
    builds.mkdir(exist_ok=True)
    reports.mkdir(parents=True, exist_ok=True)
    manifest = {'qmk_commit': provenance['qmk_commit'], 'upstream_keyboard': provenance['upstream_keyboard'],
                'compiler': output(['arm-none-eabi-gcc', '--version']).splitlines()[0],
                'submodules': submodules, 'hardware_tested': False, 'files': {}, 'source_sha256': {}}
    staged = []
    for variant in VARIANTS:
        name = f'uni_kb2040_{variant}'
        log = reports / f'build-{variant}.log'
        print(f'Building {variant}; log: {log}', flush=True)
        with log.open('w') as stream:
            subprocess.run(['qmk', 'compile', '-c', '-kb', 'uni_kb2040', '-km', variant],
                           cwd=qmk, stdout=stream, stderr=subprocess.STDOUT, check=True)
        binary = qmk / f'{name}.uf2'
        record = check_uf2(binary)
        symbols = output(['arm-none-eabi-nm', str(qmk / f'.build/{name}.elf')])
        symbol_names = {line.split()[-1] for line in symbols.splitlines() if line.split()}
        require(('process_steno' in symbol_names) == (variant == 'default'), f'{variant}: incorrect serial steno feature')
        require(('process_plover_hid' in symbol_names) == (variant == 'hid'), f'{variant}: incorrect HID feature')
        record['protocol'] = {'default': 'Gemini PR', 'hid': 'Plover HID', 'qwerty': 'USB keyboard NKRO'}[variant]
        record['protocol_symbols_verified'] = True
        manifest['files'][binary.name] = record
        staged.append(binary)
    for path in sorted(local.rglob('*')):
        if path.is_file():
            manifest['source_sha256'][str(path.relative_to(FIRMWARE))] = digest(path)
    manifest['source_sha256']['upstream.json'] = digest(FIRMWARE / 'upstream.json')
    # Publish only after every variant passes.
    for binary in staged:
        shutil.copyfile(binary, builds / binary.name)
    (builds / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    print('All three builds, protocol selections, UF2 blocks and upstream comparisons passed.')


if __name__ == '__main__':
    main()
