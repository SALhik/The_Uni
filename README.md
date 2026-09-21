# The Uni v2 - KB2040 modification

A 28-key unibody stenography keyboard based on Peter C. Park / StenoKeyboards' Uni v2, modified for an Adafruit KB2040 (RP2040, USB-C). This is an independent modification, not an official StenoKeyboards revision.

**Prototype status: all eight boards pass KiCad 10.0.6 DRC; the main schematic passes ERC and native PCB parity with zero findings.** The KB2040 firmware adapts the official Uni v4 QMK source and provides Gemini PR, Plover HID and QWERTY test builds. The repaired design and fresh fabrication outputs are ready for a small prototype, subject to fabricator CAM review and physical assembly tests. See the [fix report](docs/pcb-review.md) and [firmware comparison](docs/firmware-comparison.md).

## Open the design

Open `unisplit_orthosteno.kicad_pro` in **KiCad 10.0.6 or later**. The schematic, eight boards and local libraries use KiCad 10 format. Validation used a temporary copy of 10.0.6; the installed application was not replaced.

Clone with submodules, or initialize an existing clone:

```sh
git submodule update --init --recursive
```

Project symbol definitions are in `uni-symbols.kicad_sym`; library paths use `${KIPRJMOD}`. Third-party libraries remain pinned submodules. Project JSON settings retain their compatible schema; their version numbers were not manually changed.

## Repository map

| Path | Purpose |
| --- | --- |
| `unisplit_orthosteno.kicad_*` | Main keyboard schematic, PCB and project |
| `schematic.pdf` | Current schematic export |
| `uni-symbols.kicad_sym`, `uni-footprints.pretty/` | Project-owned libraries |
| `Case/` | Checked plate sources and assembly-clearance guidance |
| `Firmware/` | Built KB2040 UF2 files, current source, and historical AVR files |
| `jlcpcb/` | Current prototype package in `prototype/`; legacy exports retained separately |
| `reports/fixes/` | Current ERC, DRC, firmware and connectivity evidence |
| `reports/pcb-review/` | Historical pre-fix review evidence |
| `scripts/check_design.py` | Repeatable matrix, PCB pad-net and assembly-coordinate checks |
| `docs/pcb-review.md` | Findings, remaining work and validation limits |
| `docs/modification-history.md` | Earlier modification notes, preserved as historical context |
| `Pics/`, `3d Printed Keycaps/` | Original illustrations and optional keycap designs |

## Hardware and firmware

The board uses 28 switches, 28 SOD-123 diodes, one reset switch, and one KB2040. The module must be mounted using through-hole headers or suitable sockets, with its USB connector toward the top board edge. Check the module pin labels and physical clearance before soldering; do not attempt flush castellated mounting onto this PCB.

The matrix is 3 x 11, with six populated positions in the third row and `COL2ROW` diode orientation. KB2040 GPIO mapping and firmware requirements are in [Firmware/README.md](Firmware/README.md).

## Repeat the checks

With KiCad 10 installed:

```sh
python3 scripts/check_design.py
kicad-cli sch erc --format json -o build/checks/erc.json unisplit_orthosteno.kicad_sch
kicad-cli pcb drc --format json --all-track-errors --schematic-parity --refill-zones --exit-code-violations -o build/checks/drc.json unisplit_orthosteno.kicad_pcb
```

On macOS, the CLI may be at `/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli`. The Python check detects this location automatically. The current design passes these checks. `python3 scripts/export_fabrication.py` checks every board and regenerates the fabrication package only if all checks pass. Refill is in memory; these commands do not save changes to the PCB.

## Attribution

Original design: Peter C. Park / [StenoKeyboards](https://www.stenokeyboards.com/). Hardware is licensed under CC BY-NC-SA 4.0; see [LICENSE.txt](LICENSE.txt). Firmware retains its existing GPL notices, and third-party libraries retain their own licenses.
