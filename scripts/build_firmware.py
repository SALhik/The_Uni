#!/usr/bin/env python3
"""Build and verify the KB2040 variants using the pinned QMK checkout.

Requires qmk and arm-none-eabi tools on PATH. Run check_design.py separately
to compare the firmware pin configuration with the schematic and PCB.
"""
from contextlib import contextmanager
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
VARIANTS = ('default', 'hid', 'qwerty', 'diagnostic')
# The KB2040 model the firmware must be built with, mirrored from the official
# Pico SDK board header and re-checked against it at build time.
BOARD_OVERRIDES = {'PICO_XOSC_STARTUP_DELAY_MULTIPLIER': 64,
                   'PICO_FLASH_SIZE_BYTES': 8 * 1024 * 1024,
                   'PICO_RP2040_B0_SUPPORTED': 0}
EEPROM_BASE = 0x107FE000
FLASH_END = 0x10800000
XOSC_STARTUP_DELAY = 3008
IDENTITY_MAGIC = 0x4B423230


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


def defines(text):
    """Collect `#define NAME VALUE` pairs, ignoring guards and function macros."""
    return {name: value.strip() for name, value in re.findall(r'^#\s*define\s+(\w+)[ \t]+([^\n]+)$', text, re.M)}


def number(expression):
    """Evaluate the small integer expressions the SDK board headers use."""
    cleaned = re.sub(r'\b(\d+)[uU][lL]*\b', r'\1', expression.split('//')[0]).strip()
    require(re.fullmatch(r'[0-9()*+\- ]+', cleaned), f'Unsupported constant expression: {expression!r}')
    return eval(cleaned, {'__builtins__': {}})  # noqa: S307 - digits and arithmetic only


def board_configuration(local, upstream, qmk):
    """The generic RP2040 board models a Pico; check our overrides against Adafruit's own header."""
    recovery = (upstream / 'rp_2040/config.h').read_text()
    config = (local / 'config.h').read_text()
    require(config.startswith(recovery), 'Recovery configuration differs from upstream')
    ours = defines(config[len(recovery):])
    official = defines((qmk / 'lib/pico-sdk/src/boards/include/boards/adafruit_kb2040.h').read_text())
    require(set(ours) == set(BOARD_OVERRIDES), f'Unexpected board configuration: {sorted(ours)}')
    for name in BOARD_OVERRIDES:
        require(number(ours[name]) == number(official[name]) == BOARD_OVERRIDES[name],
                f'{name} differs from the official Adafruit KB2040 definition')
    return {'board': 'adafruit_kb2040', 'overrides': {n: number(ours[n]) for n in BOARD_OVERRIDES}}


def stage2_bootloader(qmk):
    """QMK compiles one prebuilt stage-2 blob; the KB2040 needs the default W25Q variant."""
    source = (qmk / 'platforms/chibios/vendors/RP/stage2_bootloaders.c').read_text()
    default = source.rsplit('#else', 1)[1].split('#endif', 1)[0]
    blob = bytes(int(x, 16) for x in re.findall(r'0x([0-9a-fA-F]{2})', default))
    require(len(blob) == 256, 'Unexpected stage-2 boot loader length')
    return blob


def flash_image(path):
    """Map the published UF2 back to flash addresses so constants can be read from it."""
    data = path.read_bytes()
    image = {}
    for i in range(len(data) // 512):
        block = data[i * 512:(i + 1) * 512]
        address, size = struct.unpack_from('<2I', block, 12)
        image[address] = block[32:32 + size]
    def read(address, length):
        pages = [image.get(a & ~0xFF) for a in range(address, address + length)]
        require(all(pages), f'{address:#x}+{length} is not in the published image')
        return bytes(page[a & 0xFF] for page, a in zip(pages, range(address, address + length)))
    return read


def check_board_image(elf, uf2, boot2):
    """Read the linked flash model and the compiled board constants out of the shipped image."""
    symbols = {}
    for line in output(['arm-none-eabi-nm', '-S', str(elf)]).splitlines():
        parts = line.split()
        if len(parts) >= 3:
            symbols[parts[-1]] = (int(parts[0], 16), int(parts[1], 16) if len(parts) == 4 else 0)
    require(symbols.get('__flash1_end__', (0, 0))[0] == FLASH_END, 'Firmware is not linked against the KB2040 8 MiB flash')
    address, size = symbols.get('uni_board_identity', (0, 0))
    require(size == 20, 'Board identity block missing from the build')
    read = flash_image(uf2)
    magic, flash_bytes, eeprom, multiplier, delay = struct.unpack('<5I', read(address, size))
    require(magic == IDENTITY_MAGIC, 'Board identity magic differs')
    require(flash_bytes == BOARD_OVERRIDES['PICO_FLASH_SIZE_BYTES'], 'Compiled flash size is not 8 MiB')
    require(eeprom == EEPROM_BASE, f'Wear-levelling base is {eeprom:#x}, expected {EEPROM_BASE:#x}')
    require(multiplier == BOARD_OVERRIDES['PICO_XOSC_STARTUP_DELAY_MULTIPLIER'], 'Compiled crystal multiplier differs')
    require(delay == XOSC_STARTUP_DELAY, f'Compiled crystal startup delay is {delay}, expected {XOSC_STARTUP_DELAY}')
    require(read(0x10000000, 256) == boot2, 'Stage-2 boot loader differs from the pinned W25Q image')
    return {'flash_region_end': hex(FLASH_END), 'flash_size_bytes': flash_bytes, 'eeprom_base': hex(eeprom),
            'xosc_startup_delay_multiplier': multiplier, 'xosc_startup_delay': delay,
            'stage2_sha256': hashlib.sha256(boot2).hexdigest()}


@contextmanager
def patched_qmk(qmk):
    """Apply the reviewed patch temporarily; restore only its own source files."""
    patch = FIRMWARE / 'patches/plover-hid-reliable-queue.patch'
    paths = [line[6:] for line in patch.read_text().splitlines() if line.startswith('+++ b/')]
    originals = {name: (qmk / name).read_bytes() for name in paths}
    subprocess.run(['git', 'apply', '--check', str(patch)], cwd=qmk, check=True)
    subprocess.run(['git', 'apply', str(patch)], cwd=qmk, check=True)
    try:
        yield
    finally:
        for name, data in originals.items():
            (qmk / name).write_bytes(data)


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
    board = board_configuration(local, upstream, qmk)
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
                'submodules': submodules, 'hardware_tested': False, 'board': board, 'files': {}, 'source_sha256': {}}
    from test_firmware import run as test_firmware
    with patched_qmk(qmk):
        fault_tests = test_firmware(qmk)
        boot2 = stage2_bootloader(qmk)
        staged = []
        for variant in VARIANTS:
            name = f'uni_kb2040_{variant}'
            log = reports / f'build-{variant}.log'
            print(f'Building {variant}; log: {log}', flush=True)
            with log.open('w') as stream:
                subprocess.run(['qmk', 'compile', '-c', '-kb', 'uni_kb2040', '-km', variant],
                               cwd=qmk, stdout=stream, stderr=subprocess.STDOUT, check=True)
            log.write_text('\n'.join(line.rstrip() for line in log.read_text().splitlines()) + '\n')
            require('sym_defer_pk.c' in log.read_text(), f'{variant}: per-key debounce missing')
            binary = qmk / f'{name}.uf2'
            record = check_uf2(binary)
            symbols = output(['arm-none-eabi-nm', str(qmk / f'.build/{name}.elf')])
            symbol_names = {line.split()[-1] for line in symbols.splitlines() if line.split()}
            require(('process_steno' in symbol_names) == (variant == 'default'), f'{variant}: incorrect serial steno feature')
            require(('process_plover_hid' in symbol_names) == (variant == 'hid'), f'{variant}: incorrect HID feature')
            record['protocol'] = {'default': 'Gemini PR', 'hid': 'Plover HID', 'qwerty': 'USB keyboard NKRO', 'diagnostic': 'USB keyboard NKRO + raw matrix console'}[variant]
            record['protocol_symbols_verified'] = True
            record['board'] = check_board_image(qmk / f'.build/{name}.elf', binary, boot2)
            manifest['files'][binary.name] = record
            staged.append(binary)
        for path in sorted(local.rglob('*')):
            if path.is_file():
                manifest['source_sha256'][str(path.relative_to(FIRMWARE))] = digest(path)
        manifest['source_sha256']['upstream.json'] = digest(FIRMWARE / 'upstream.json')
        manifest['source_sha256']['patches/plover-hid-reliable-queue.patch'] = digest(FIRMWARE / 'patches/plover-hid-reliable-queue.patch')
        manifest['build_script_sha256'] = digest(Path(__file__))
        manifest['test_script_sha256'] = digest(ROOT / 'scripts/test_firmware.py')
        manifest['fault_tests'] = fault_tests
        # Publish only after every variant passes.
        for binary in staged:
            shutil.copyfile(binary, builds / binary.name)
        (builds / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    print('All four builds, protocol selections, UF2 blocks and upstream comparisons passed.')


if __name__ == '__main__':
    main()
