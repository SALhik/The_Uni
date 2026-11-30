# Implemented fixes - KB2040 prototype R1

> **Superseded historical record.** Not release authority: its geometry, firmware and package statements predate the [2026-09-22 design review](uni-v2-design-review-2026-09-22.md) fixes. Current state: [resolution record](uni-v2-design-review-2026-09-22-resolution.md), [acceptance guide](uni-v2-kb2040-hardware-test-and-acceptance.md) and `jlcpcb/prototype/manifest.json`.

The main board now passes KiCad **10.0.6** DRC and native schematic parity with **zero errors, warnings or unrouted connections**. Its schematic passes ERC. The KB2040 firmware now adapts the official Uni v4 QMK source, with Gemini PR, Plover HID and QWERTY variants; see the [firmware comparison](firmware-comparison.md) for current build verification. The logical check confirms all 28 keys, 138 electrical pins, 50 nets, firmware GPIO/layout mapping and 29 assembly positions.

The files are suitable for a **small prototype after fabricator CAM review**, not a production-qualified design. No board was powered, no switches were fitted, and no enclosure was physically tested. The earlier findings remain available in [the original review](review-2026-09-10.md); its reports and geometry-preservation claim describe the earlier migration, before these intentional repairs.

## Fixes made

| Finding | Implemented fix |
| --- | --- |
| Overlapping switch locator holes | Replaced each pair with one 2.17 x 1.75 mm NPTH slot, preserving coverage of both original hole positions. |
| Overlapping plated holes and zero annular rings | Shared pad 1 now uses a 2.06 mm round plated hole and 2.84 mm copper land (0.39 mm annulus); the prior short-slot revision is superseded. See the September 21 remediation notes. |
| Embedded switch differed from library | Saved the repaired geometry in the project footprint library and pointed all 28 board/schematic switches to it. MX/Alps/Choc support is retained by geometry; physical switch fit still requires a prototype. |
| Two arc clearance failures | Adjusted their curvature and width to 0.20 mm while retaining connected endpoints. |
| Permissive manufacturing rules | Set 0.20 mm copper clearance/track width, 0.30 mm edge clearance, 0.25 mm hole clearance, 0.15 mm via annular width and silk clearance. Rerouted nearby copper to clear the new slots under these rules. |
| Dangling routes | Removed two microscopic artifacts and two redundant segments lying on existing same-net routes. No unrouted connection remains. |
| Silkscreen collisions | Repositioned switch/diode references and adjusted module labels, preserving readable diode polarity markings. |
| 117 native schematic-parity warnings | Restored missing schematic symbol-instance records and full PCB symbol paths, then synchronized escaped unused-pin net names. Native parity is now clean; no warning was waived. |
| AVR-only firmware | Added a native RP2040 definition with verified GPIO mapping, then aligned it with official Uni v4 QMK sources. Builds cover Gemini PR, Plover HID and NKRO QWERTY testing, with Bootmagic and double-tap-reset recovery. |
| Reset assembly footprint | Replaced the TL3342 footprint/model with the KiCad XKB TS-1187A footprint matching BOM part C318884; retained the existing reset/GND connections and placement. |
| Mechanical plate DRC failures | Removed unnecessary copper features and fills, changed mount holes to NPTH at the same drill diameters, and made modified mechanical features self-contained. Moved three clipped back-plate artwork polygons onto the fabrication layer. |
| Stale fabrication output | Added a gated export script and a current package in `jlcpcb/prototype/`, with separate routed plated/non-plated drill files, assembly data and source/output hashes. |

No DRC exclusions were added, and no failing rule was disabled. The new minimum rules are stricter than the original project. Third-party footprint submodules were not modified.

## Verification

| Check | Result |
| --- | --- |
| Main PCB physical DRC, including all track errors | 0 findings |
| Main PCB unconnected items | 0 |
| Main schematic/PCB parity | 0 findings |
| Main schematic ERC | 0 findings |
| Back plate, MX/Choc plate, Alps plate | 0 DRC findings each |
| Four full-case outline boards | 0 DRC findings each |
| Logical matrix, rails, reset and unused pins | Pass |
| Firmware GPIO map and 28 matrix positions | Pass |
| Assembly references, positions, rotations and side | Pass; 29 parts |
| Gemini PR, Plover HID and QWERTY firmware | See current three-build verification and hashes in `Firmware/kb2040/builds/manifest.json` |

Original hardware-fix evidence is in [reports/fixes](../reports/fixes/); current firmware build logs and the repeated GPIO/matrix audit are in [reports/firmware-comparison](../reports/firmware-comparison/). Firmware hashes, exact QMK commit and compiler version are in [Firmware/kb2040/builds/manifest.json](../Firmware/kb2040/builds/manifest.json). The fabrication manifest fingerprints every exported board, the main schematic/project, and local libraries.

## Remaining physical work

1. Have the fabricator review the routed slots and plated annular copper in its CAM preview. Order a small prototype before a larger run.
2. Verify the assembler's diode cathode orientation: pad 1 is cathode/row. The exported bottom-side angle is not a guarantee of the assembler's library convention.
3. Dry-fit the chosen MX, Alps or Choc switches in the new slots. Confirm pin seating, solder access and the switch-specific plate height.
4. Use through-hole module mounting with insulation and clearance. [Case/README.md](../Case/README.md) defines an open-sided sandwich allowance using 2.54 mm module spacing and 12 mm back-plate standoffs. The existing full printed enclosure remains unqualified for the chosen headers and cable; clean outline DRC is not a solid-model fit test.
5. Check unpowered continuity and unintended shorts, then test USB, all keys/chords, Gemini PR and Plover HID output, reset and bootloader recovery on the built board.

These are physical acceptance tests, not failures that can be resolved by changing a CAD setting. No fabrication order or firmware flashing was performed.
