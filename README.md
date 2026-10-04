# The Uni v2 - KB2040 modification

A 28-key unibody stenography keyboard based on Peter C. Park / StenoKeyboards' Uni v2, modified for an Adafruit KB2040 (RP2040, USB-C). This is an independent modification, not an official StenoKeyboards revision.

**Status: engineering prototype (carrier `UNI2-CARRIER` rev A, firmware 2.1.0), not production-ready.** All eight boards pass KiCad 10.0.6 DRC; the main schematic passes ERC and native PCB parity with zero findings. The fixes for the [2026-09-22 design review](docs/uni-v2-design-review-2026-09-22.md) are recorded in the [resolution record](docs/uni-v2-design-review-2026-09-22-resolution.md): KB2040 board configuration in the firmware, assembly-side module orientation marks, labelled bottom-side test pads, fiducials, controlled revision/finish, geometry and provenance release gates, and a USB event-queue resynchronization fix. Switch-footprint fit, the mechanical stack, ESD, USB identity and firmware behavior still require the physical qualification in review section 9 before volume production. The KB2040 firmware adapts the official Uni v4 QMK source and provides Gemini PR, Plover HID, QWERTY and raw-matrix diagnostic builds; see the [firmware comparison](docs/firmware-comparison.md).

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
| `schematic.pdf` | Schematic reference drawing; `.kicad_sch` is authoritative |
| `uni-symbols.kicad_sym`, `uni-footprints.pretty/` | Project-owned libraries |
| `Case/` | Checked plate sources and assembly-clearance guidance |
| `Firmware/` | Built KB2040 UF2 files, current source, and historical AVR files |
| `jlcpcb/` | Current prototype package in `prototype/`; legacy exports retained separately |
| `reports/fixes/` | Current ERC, DRC, manufacturing and connectivity evidence from the last export |
| `reports/pcb-review/` | Historical pre-fix review evidence |
| `scripts/check_design.py`, `scripts/check_manufacturing.py` | Repeatable matrix, pad-net, test-pad, approved-part, placement, drill-geometry and mounting checks |
| `docs/uni-v2-design-review-2026-09-22.md` | Current design review; [resolution record](docs/uni-v2-design-review-2026-09-22-resolution.md) |
| `docs/uni-v2-kb2040-hardware-test-and-acceptance.md`, `docs/revision-acceptance.md` | Prototype acceptance, orientation containment, probe access and end-of-line checks |
| `docs/uni-v2-release-control.md`, `docs/uni-v2-electromechanical-bom-and-stackup.md` | Revision/marking, order specification, USB identity, release provenance, AVL and stack-up |
| `docs/review-*.md`, `docs/pcb-review.md` | Superseded historical reviews |
| `docs/modification-history.md` | Earlier modification notes, preserved as historical context |
| `Pics/`, `3d Printed Keycaps/` | Original illustrations and optional keycap designs |

## Hardware and firmware

The board uses 28 switches, 28 SOD-123 diodes, one reset switch, and one KB2040. The module must be mounted on the back (`B.Cu`) face using through-hole headers or suitable sockets, its components facing away from the PCB and its USB connector toward the top board edge, exactly as the back silkscreen inside the U1 outline shows (`KB2040 THIS FACE`, `USB` arrow, `PIN1`). A reversed or mirrored module would short its 3.3 V output to ground, so U1 position 24 (RAW, unused) is deliberately undrilled (`NO PIN 24`): remove header pin 24 (and block socket position 24 if a socket is used) and the module can seat only the correct way. Before first USB power, still measure `3V3` to `GND` unpowered and power up current-limited, per the [acceptance guide](docs/uni-v2-kb2040-hardware-test-and-acceptance.md). Do not attempt flush castellated mounting onto this PCB.

The matrix is 3 x 11, with six populated positions in the third row and `COL2ROW` diode orientation. KB2040 GPIO mapping and firmware requirements are in [Firmware/README.md](Firmware/README.md).

## Repeat the checks

With KiCad 10 installed:

```sh
python3 scripts/check_design.py
kicad-cli sch erc --format json -o build/checks/erc.json unisplit_orthosteno.kicad_sch
kicad-cli pcb drc --format json --all-track-errors --schematic-parity --refill-zones --exit-code-violations -o build/checks/drc.json unisplit_orthosteno.kicad_pcb
```

On macOS, the CLI may be at `/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli`. The Python check detects this location automatically. The current design passes these checks. `python3 scripts/export_fabrication.py` checks every board and regenerates the fabrication package only if all checks pass. The standalone DRC example refills in memory. The fabrication exporter saves refilled zones before exporting, so the released copper matches the checked board.

## Attribution

Original design: Peter C. Park / [StenoKeyboards](https://www.stenokeyboards.com/). Hardware is licensed under CC BY-NC-SA 4.0; see [LICENSE.txt](LICENSE.txt). Firmware retains its existing GPL notices, and third-party libraries retain their own licenses.
