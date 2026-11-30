#!/usr/bin/env python3
"""Build and verify the Uni firmware variants using the pinned QMK checkout.

--revision B (default) builds Firmware/rp2040, the on-board RP2040 carrier;
--revision A builds Firmware/kb2040, the Adafruit KB2040 carrier.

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
from typing import NamedTuple, Optional
import struct
import subprocess

ROOT = Path(__file__).resolve().parents[1]
FIRMWARE = ROOT / 'Firmware'
VARIANTS = ('default', 'hid', 'qwerty', 'diagnostic')
XOSC_STARTUP_DELAY = 3008
XOSC_STARTUP_REGISTER = 0x4002400C  # XOSC_BASE + STARTUP offset (RP2040 datasheet 2.16.7)
KB2040_HEADER = 'lib/pico-sdk/src/boards/include/boards/adafruit_kb2040.h'


class Revision(NamedTuple):
    letter: str
    directory: Path
    board: str
    overrides: dict
    eeprom_base: int
    flash_end: int
    identity_magic: int
    sdk_header: Optional[str]  # official board header the overrides must equal, if one exists
    log_prefix: str


REVISIONS = {
    # Rev A: Adafruit KB2040 module, 8 MiB flash. Overrides mirror the official SDK header and are re-checked against it.
    'A': Revision('A', FIRMWARE / 'kb2040', 'adafruit_kb2040',
                  {'PICO_XOSC_STARTUP_DELAY_MULTIPLIER': 64, 'PICO_FLASH_SIZE_BYTES': 8 * 1024 * 1024,
                   'PICO_RP2040_B0_SUPPORTED': 0},
                  0x107FE000, 0x10800000, 0x4B423230, KB2040_HEADER, 'build-kb2040-'),
    # Rev B: the carrier's own RP2040 circuit (16 MiB W25Q128JV, 12 MHz crystal). There is no Pico SDK
    # board header for it, so these are the reference values and config.h must match them exactly.
    'B': Revision('B', FIRMWARE / 'rp2040', 'uni_rev_b_onboard_rp2040',
                  {'PICO_XOSC_STARTUP_DELAY_MULTIPLIER': 64, 'PICO_FLASH_SIZE_BYTES': 16 * 1024 * 1024,
                   'PICO_RP2040_B0_SUPPORTED': 0},
                  0x10FFE000, 0x11000000, 0x554E4942, None, 'build-'),
}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def output(args, cwd=None):
    return subprocess.check_output(args, cwd=cwd, text=True).strip()


def require_clean(path, what):
    clean = subprocess.run(['git', 'diff', '--quiet', 'HEAD', '--'], cwd=path).returncode == 0
    require(clean, f'{what} at {path} has uncommitted changes; use a clean checkout')


def keys(path):
    body = path.read_text().split('= LAYOUT(', 1)[1].split(')', 1)[0]
    return [key.replace('STN_', 'ST_') for key in re.findall(r'\b(?:STN|ST|KC)_[A-Z0-9]+\b', body)]


def check_uf2(path, rev):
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
        require(address + size <= rev.flash_end, f'Firmware exceeds the rev {rev.letter} flash')
    return {'sha256': digest(path), 'bytes': len(data), 'uf2_family': 'RP2040', 'blocks': count}


def defines(text):
    """Collect `#define NAME VALUE` pairs, ignoring guards and function macros."""
    return {name: value.strip() for name, value in re.findall(r'^#\s*define\s+(\w+)[ \t]+([^\n]+)$', text, re.M)}


def number(expression):
    """Evaluate the small integer expressions the SDK board headers use."""
    cleaned = re.sub(r'\b(\d+)[uU][lL]*\b', r'\1', expression.split('//')[0]).strip()
    require(re.fullmatch(r'[0-9()*+\- ]+', cleaned), f'Unsupported constant expression: {expression!r}')
    return eval(cleaned, {'__builtins__': {}})  # noqa: S307 - digits and arithmetic only


def board_configuration(local, upstream, qmk, rev):
    """The generic RP2040 board models a Pico; check our overrides against the carrier's reference values."""
    recovery = (upstream / 'rp_2040/config.h').read_text()
    config = (local / 'config.h').read_text()
    require(config.startswith(recovery), 'Recovery configuration differs from upstream')
    ours = defines(config[len(recovery):])
    require(set(ours) == set(rev.overrides), f'Unexpected board configuration: {sorted(ours)}')
    official = defines((qmk / rev.sdk_header).read_text()) if rev.sdk_header else None
    for name, expected in rev.overrides.items():
        require(number(ours[name]) == expected, f'{name} differs from the Uni rev {rev.letter} board definition')
        if official:
            require(number(official[name]) == expected, f'{name} differs from the official {rev.board} definition')
    return {'board': rev.board, 'overrides': {n: number(ours[n]) for n in rev.overrides}}


def stage2_bootloader(qmk):
    """QMK compiles one prebuilt stage-2 blob; the W25Q flash needs the default W25Q variant."""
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


def xosc_startup_delay(elf):
    """Evaluate the compiled SDK xosc_init up to its STARTUP register store.

    The identity block only shows what uni_kb2040.c saw; this reads the value
    the Pico SDK itself programs. Only the straight-line constant arithmetic
    GCC emits for it is understood; anything else fails closed.
    """
    listing = output(['arm-none-eabi-objdump', '-d', '--disassemble=xosc_init', str(elf)])
    rows = [line.split('\t') for line in listing.splitlines() if re.match(r'\s*[0-9a-f]+:\t', line)]
    words = {int(r[0].strip(' :'), 16): int(r[3], 16) for r in rows if len(r) > 3 and r[2] == '.word'}
    regs = {}
    known = lambda r: r in regs
    imm = lambda text: int(text.lstrip('#'), 0) if text.startswith('#') else None
    for row in rows:
        op, args, comment = row[2], row[3] if len(row) > 3 else '', row[4] if len(row) > 4 else ''
        a = [x.strip() for x in args.replace('[', '').replace(']', '').split(',')]
        if op == 'movs' and len(a) == 2 and imm(a[1]) is not None:
            regs[a[0]] = imm(a[1])
        elif op == 'lsls' and len(a) == 3 and known(a[1]) and imm(a[2]) is not None:
            regs[a[0]] = (regs[a[1]] << imm(a[2])) & 0xFFFFFFFF
        elif op == 'adds' and len(a) == 2 and known(a[0]) and imm(a[1]) is not None:
            regs[a[0]] = (regs[a[0]] + imm(a[1])) & 0xFFFFFFFF
        elif op == 'ldr' and a[1] == 'pc':
            regs[a[0]] = words[int(re.search(r'\(([0-9a-f]+)', comment).group(1), 16)]
        elif op == 'str':
            offset = imm(a[2]) if len(a) == 3 else 0
            if known(a[1]) and offset is not None and regs[a[1]] + offset == XOSC_STARTUP_REGISTER:
                require(known(a[0]), 'xosc_init writes an unresolved STARTUP value')
                return regs[a[0]]
        elif op.startswith('b') or op in ('.word', 'pop'):
            break
        else:
            regs.pop(a[0], None)
    raise ValueError('Could not find the XOSC STARTUP store in xosc_init')


def check_board_image(elf, uf2, boot2, rev):
    """Read the linked flash model and the compiled board constants out of the shipped image."""
    symbols = {}
    for line in output(['arm-none-eabi-nm', '-S', str(elf)]).splitlines():
        parts = line.split()
        if len(parts) >= 3:
            symbols[parts[-1]] = (int(parts[0], 16), int(parts[1], 16) if len(parts) == 4 else 0)
    require(symbols.get('__flash1_end__', (0, 0))[0] == rev.flash_end, f'Firmware is not linked against the rev {rev.letter} flash')
    address, size = symbols.get('uni_board_identity', (0, 0))
    require(size == 20, 'Board identity block missing from the build')
    read = flash_image(uf2)
    magic, flash_bytes, eeprom, multiplier, delay = struct.unpack('<5I', read(address, size))
    require(magic == rev.identity_magic, 'Board identity magic differs')
    require(flash_bytes == rev.overrides['PICO_FLASH_SIZE_BYTES'], f'Compiled flash size is not {rev.overrides["PICO_FLASH_SIZE_BYTES"] >> 20} MiB')
    require(eeprom == rev.eeprom_base, f'Wear-levelling base is {eeprom:#x}, expected {rev.eeprom_base:#x}')
    require(multiplier == rev.overrides['PICO_XOSC_STARTUP_DELAY_MULTIPLIER'], 'Compiled crystal multiplier differs')
    require(delay == XOSC_STARTUP_DELAY, f'Compiled crystal startup delay is {delay}, expected {XOSC_STARTUP_DELAY}')
    sdk_delay = xosc_startup_delay(elf)
    require(sdk_delay == XOSC_STARTUP_DELAY, f'SDK xosc_init programs STARTUP = {sdk_delay}, expected {XOSC_STARTUP_DELAY}')
    require(read(0x10000000, 256) == boot2, 'Stage-2 boot loader differs from the pinned W25Q image')
    return {'flash_region_end': hex(rev.flash_end), 'flash_size_bytes': flash_bytes, 'eeprom_base': hex(eeprom),
            'xosc_startup_delay_multiplier': multiplier, 'xosc_startup_delay': delay,
            'xosc_init_startup_delay': sdk_delay,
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
    parser.add_argument('--revision', choices=sorted(REVISIONS), default='B', help='hardware revision to build (default: B)')
    args = parser.parse_args()
    rev = REVISIONS[args.revision]
    qmk = args.qmk_dir.resolve()
    provenance = json.loads((FIRMWARE / 'upstream.json').read_text())
    require(output(['git', 'rev-parse', 'HEAD'], qmk) == provenance['qmk_commit'], 'Wrong QMK revision')
    require_clean(qmk, 'QMK checkout')
    # Only the libraries needed for these RP2040 builds must be initialized.
    submodules = {}
    for name in ('chibios', 'chibios-contrib', 'pico-sdk', 'printf'):
        rel = f'lib/{name}'
        expected = output(['git', 'ls-tree', 'HEAD', rel], qmk).split()[2]
        actual = output(['git', 'rev-parse', 'HEAD'], qmk / rel)
        require(actual == expected, f'Wrong {rel} revision')
        require_clean(qmk / rel, f'QMK submodule {rel}')
        submodules[rel] = actual
    upstream = qmk / 'keyboards/stenokeyboards/the_uni'
    for name, sha in provenance['upstream_source_sha256'].items():
        require(digest(upstream / name) == sha, f'Upstream source changed: {name}')
    local = rev.directory / 'uni_kb2040'
    for name in ('default', 'qwerty'):
        rel = f'keymaps/{name}/keymap.c'
        require(keys(local / rel) == keys(upstream / rel), f'{name} key assignments differ from upstream')
        require(len(keys(local / rel)) == 28, f'{name} must have 28 keys')
    require((local / 'keymaps/qwerty/keymap.c').read_bytes() == (upstream / 'keymaps/qwerty/keymap.c').read_bytes(), 'QWERTY source differs from upstream')
    require(keys(local / 'keymaps/hid/keymap.c') == keys(upstream / 'keymaps/default/keymap.c'), 'HID steno layout differs')
    board = board_configuration(local, upstream, qmk, rev)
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
    builds = rev.directory / 'builds'
    reports = ROOT / 'reports/firmware-comparison'
    builds.mkdir(exist_ok=True)
    reports.mkdir(parents=True, exist_ok=True)
    manifest = {'qmk_commit': provenance['qmk_commit'], 'upstream_keyboard': provenance['upstream_keyboard'],
                'compiler': output(['arm-none-eabi-gcc', '--version']).splitlines()[0],
                'submodules': submodules, 'hardware_revision': rev.letter,
                'device_version': ours['usb']['device_version'], 'hardware_tested': False, 'board': board,
                'files': {}, 'source_sha256': {}}
    from test_firmware import run as test_firmware
    with patched_qmk(qmk):
        fault_tests = test_firmware(qmk)
        boot2 = stage2_bootloader(qmk)
        staged = []
        for variant in VARIANTS:
            name = f'uni_kb2040_{variant}'
            log = reports / f'{rev.log_prefix}{variant}.log'
            print(f'Building {variant}; log: {log}', flush=True)
            with log.open('w') as stream:
                subprocess.run(['qmk', 'compile', '-c', '-kb', 'uni_kb2040', '-km', variant],
                               cwd=qmk, stdout=stream, stderr=subprocess.STDOUT, check=True)
            log.write_text('\n'.join(line.rstrip() for line in log.read_text().splitlines()) + '\n')
            require('sym_defer_pk.c' in log.read_text(), f'{variant}: per-key debounce missing')
            binary = qmk / f'{name}.uf2'
            record = check_uf2(binary, rev)
            symbols = output(['arm-none-eabi-nm', str(qmk / f'.build/{name}.elf')])
            symbol_names = {line.split()[-1] for line in symbols.splitlines() if line.split()}
            require(('process_steno' in symbol_names) == (variant == 'default'), f'{variant}: incorrect serial steno feature')
            require(('process_plover_hid' in symbol_names) == (variant == 'hid'), f'{variant}: incorrect HID feature')
            record['protocol'] = {'default': 'Gemini PR', 'hid': 'Plover HID', 'qwerty': 'USB keyboard NKRO', 'diagnostic': 'USB keyboard NKRO + raw matrix console'}[variant]
            record['protocol_symbols_verified'] = True
            record['board'] = check_board_image(qmk / f'.build/{name}.elf', binary, boot2, rev)
            manifest['files'][binary.name] = record
            staged.append(binary)
        for path in sorted(local.rglob('*')):
            if path.is_file():
                manifest['source_sha256'][str(path.relative_to(rev.directory))] = digest(path)
        manifest['source_sha256']['upstream.json'] = digest(FIRMWARE / 'upstream.json')
        manifest['source_sha256']['patches/plover-hid-reliable-queue.patch'] = digest(FIRMWARE / 'patches/plover-hid-reliable-queue.patch')
        manifest['build_script_sha256'] = digest(Path(__file__))
        manifest['test_script_sha256'] = digest(ROOT / 'scripts/test_firmware.py')
        manifest['fault_tests'] = fault_tests
        # Publish only after every variant passes.
        for binary in staged:
            shutil.copyfile(binary, builds / binary.name)
        (builds / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    print(f'Rev {rev.letter}: all four builds, protocol selections, UF2 blocks and upstream comparisons passed.')


if __name__ == '__main__':
    main()
