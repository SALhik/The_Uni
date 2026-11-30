# The Uni v2 - RP2040 modification

A 28-key unibody stenography keyboard based on Peter C. Park / StenoKeyboards' Uni v2, modified to carry its own RP2040 controller circuit (RP2040, 16 MiB QSPI flash, 3.3 V LDO, USB-C with ESD protection) directly on the PCB. Every electronic part is machine-placed SMT on the back face; only the key switches are hand soldered. Carrier rev A used a plug-in Adafruit KB2040 module instead; it is preserved in git history. This is an independent modification, not an official StenoKeyboards revision.

**Status: engineering prototype (carrier `UNI2-CARRIER` rev B, firmware 3.0.0 built for 16 MiB flash; the UF2 files are compiled and checked but not hardware-tested), not production-ready.** The rev B main board passes KiCad 10.0.6 DRC with schematic parity and zero violations, and its schematic passes ERC; rev B has not been built or powered. The rev A history below still applies to the matrix, plates and release process. The fixes for the [2026-09-22 design review](docs/uni-v2-design-review-2026-09-22.md) are recorded in the [resolution record](docs/uni-v2-design-review-2026-09-22-resolution.md): KB2040 board configuration in the firmware, assembly-side module orientation marks, labelled bottom-side test pads, fiducials, controlled revision/finish, geometry and provenance release gates, and a USB event-queue resynchronization fix. Switch-footprint fit, the mechanical stack, ESD, USB identity and firmware behavior still require the physical qualification in review section 9 before volume production. The firmware adapts the official Uni v4 QMK source and provides Gemini PR, Plover HID, QWERTY and raw-matrix diagnostic builds; see the [firmware comparison](docs/firmware-comparison.md).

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
| `Firmware/` | `kb2040/` (rev A, Adafruit KB2040 module) and `rp2040/` (rev B, on-board RP2040), each with QMK source (`uni_kb2040/`, historical name) and UF2 builds; shared patches; historical AVR files |
| `jlcpcb/` | Rev B order package in `rev-b/`; rev A package in `prototype/`; legacy exports retained separately |
| `reports/fixes/` | Current ERC, DRC, manufacturing and connectivity evidence from the last export |
| `reports/pcb-review/` | Historical pre-fix review evidence |
| `scripts/check_design.py`, `scripts/check_manufacturing.py` | Repeatable matrix, pad-net, test-pad, approved-part, placement, drill-geometry and mounting checks |
| `docs/uni-v2-design-review-2026-09-22.md` | Current design review; [resolution record](docs/uni-v2-design-review-2026-09-22-resolution.md) |
| `docs/uni-v2-kb2040-hardware-test-and-acceptance.md`, `docs/revision-acceptance.md` | Rev A (KB2040) prototype acceptance and end-of-line checks; module-specific steps do not apply to rev B |
| `docs/uni-v2-release-control.md`, `docs/uni-v2-electromechanical-bom-and-stackup.md` | Revision/marking, order specification, USB identity, release provenance, AVL and stack-up |
| `docs/review-*.md`, `docs/pcb-review.md` | Superseded historical reviews |
| `docs/modification-history.md` | Earlier modification notes, preserved as historical context |
| `Pics/`, `3d Printed Keycaps/` | Original illustrations and optional keycap designs |

## Hardware and firmware

The board uses 28 switches, 28 SOD-123 diodes and an on-board RP2040 circuit, all SMT parts on the back (`B.Cu`) face:

| Function | Parts |
| --- | --- |
| MCU | RP2040 (U1, QFN-56, exposed pad with 0.3 mm thermal vias), 12 MHz ABM8-272-T3 crystal (Y1) with 15 pF load caps and 1 k XOUT series resistor |
| Flash | W25Q128JVSIQ 16 MiB QSPI (U2) |
| Power | USB-C VBUS through a 500 mA PTC fuse (F1) to an AP2112K-3.3 LDO (U3); 100 nF per supply pin, 1 uF bulk on 3V3 and on the 1.1 V core rail, 10 uF at the LDO input and output |
| USB | HRO TYPE-C-31-M-12 receptacle (J1) at the top edge, 5.1 k CC pull-downs, USBLC6-2SC6 ESD array (U4), 27 ohm series resistors |
| Controls | RESET (SW1, drives RUN, 10 k pull-up) and BOOT (SW2, pulls QSPI_SS low through 1 k) tact switches, TS-1187A |
| Test | SMD test pads TP1-TP7: GND, 3V3, 1V1, 5V, RST, SWCLK, SWDIO (SWD is now exposed) |

The approved part numbers and LCSC codes are in [`jlcpcb/assembly/approved-parts.json`](jlcpcb/assembly/approved-parts.json). Order the board fully assembled on the bottom side, then solder only the 28 key switches from the top. Before first USB power, measure `3V3` and `5V` to `GND` unpowered at the test pads and power up current-limited.

The matrix is 3 x 11, with six populated positions in the third row and `COL2ROW` diode orientation. The RP2040 GPIO assignment is unchanged from rev A, so the matrix firmware is unchanged; see [Firmware/README.md](Firmware/README.md) for both firmware sets and how to flash them.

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
