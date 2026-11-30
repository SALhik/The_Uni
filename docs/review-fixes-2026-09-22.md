# Uni v2 review fixes

> **Superseded historical record.** Not release authority: its geometry, firmware and package statements predate the [2026-09-22 design review](uni-v2-design-review-2026-09-22.md) fixes. Current state: [resolution record](uni-v2-design-review-2026-09-22-resolution.md), [acceptance guide](uni-v2-kb2040-hardware-test-and-acceptance.md) and `jlcpcb/prototype/manifest.json`.

This implements the six findings in the [September 21 review](review-2026-09-21.md). Fabrication outputs are in `jlcpcb/prototype/`; firmware version **2.0.2** is in `Firmware/kb2040/builds/`. These remain prototype releases requiring physical acceptance.

| Finding | Implemented change | Verification |
| --- | --- | --- |
| F1: short plated slots | All 28 shared pad-1 holes changed to round 2.06 mm drills with 2.84 mm lands. Each round opening contains the previous oblong, preserving nominal pin clearance and 0.39 mm annulus. | Native DRC/parity; a supplier-specific validator rejects plated slots below 2:1. Final drill export contains no routed plated slots. |
| F2: Alps retention | All Alps mounting holes are 2.2 mm for M2. Thumb-area mounting centers moved from y=127 to y=116 mm on the carrier and matching plates/case outlines to clear switch housings. | All eight boards pass DRC. Assembly validator compares six centers and diameters, including the backplate mirror transform. |
| F3: global debounce | Explicit 5 ms symmetric per-key debounce in all firmware builds. | Actual QMK C passes noisy-neighbor press/release and timer-wrap fault tests; every clean build compiles `sym_defer_pk`. |
| F4: forgotten HID reports | Pinned QMK patch adds delivery-aware application queueing, a nonblocking ChibiOS endpoint sender, and state resynchronization on USB session changes. | Failed-release retry, ordered chord, session resync, overflow, invalid-button and inactive/full/suspended endpoint tests pass; patched HID builds for RP2040. |
| F5: incomplete assembly validation | Approved MPN/LCSC/footprint/value authority; schematic and PCB identities checked; exact per-reference quantity and placement checked in both source and final supplier files. Added missing D14/SW1 LCSC metadata. | Fault injection rejects wrong supplier IDs/packages, duplicate/unknown references, coordinates, rotation, and side. |
| F6: missing component courtyards | Project-owned switch front courtyard/body and diode bottom courtyard/body. Missing courtyards are warnings; the artwork logo has an explicit exemption. | Native DRC has zero findings with the check enabled. Local footprint library loads successfully in KiCad. |

The switch courtyard is a **16 × 16 mm component housing envelope**, allowing a maximum 15.6 × 15.6 mm housing plus 0.2 mm per side. It does not model keycaps or finger/tool access. Mounting hardware is limited to 3.8 mm bearing/body diameter at the carrier/plate. Read [Case/README.md](../Case/README.md) before selecting parts. Legacy plate DXFs/STLs are incompatible with the moved thumb mounting holes; use the regenerated plates together.

Additional improvements: fabrication outputs are generated in a clean staging directory and validated before replacing the old package, with rollback if publishing fails. A fourth raw-matrix diagnostic build reports raw and debounced key states and transition counters through `qmk console`. Existing QWERTY, Gemini PR, key assignments and boot recovery remain available.

## HID interruption policy

A successful send means acceptance by the endpoint queue, not confirmation from Plover. Up to 64 pending transitions preserve a short stalled reader's press/release sequence. On application-queue overflow, pending history is replaced by the current state; already accepted endpoint reports retain their order. USB reset/configuration/suspend/resume schedules current state and discards stale pending history. This prevents the demonstrated permanently forgotten final release, but cannot guarantee every stroke through a long interruption. Check Plover's output after reconnect. See the [patch rationale and build requirements](../Firmware/patches/README.md).

The build script temporarily applies the patch to a clean pinned QMK checkout, runs C fault tests and clean-builds all four variants, then restores upstream tracked files. Copying only `uni_kb2040/` into another QMK checkout does not include the HID fix.

## Validation and evidence

- KiCad 10.0.6: main ERC, refilled main DRC/native schematic parity, and DRC for all seven mechanical boards: zero findings. Current reports: `reports/fixes/`.
- Independent audit: 50 nets, 138 logical pins, 28 matrix positions, and 29 exact assembly parts pass.
- Seven Python regression tests cover approved parts, malformed supplier data, PCB part mismatch, the old slot/M4 hole regressions, stale-output exclusion and publishing rollback.
- Actual per-key debounce, patched Plover C and the ChibiOS sender pass host fault injection. These are deterministic stubs, not a USB bus or RP2040 hardware simulation.
- Four clean RP2040 builds, UF2 block/flash checks, protocol symbols, patch/test provenance and per-key debounce checks pass. Current hashes: `Firmware/kb2040/builds/manifest.json`.
- Fresh Gerbers, separated PTH/NPTH drills, plate DXFs, BOM/POS and ZIPs generated. Current source/output hashes: `jlcpcb/prototype/manifest.json`.

Final aggregate verification is recorded in [verification.json](../reports/review-fixes-2026-09-22/verification.json): 27 fabrication source hashes, 62 output hashes, 13 firmware source hashes and four UF2 hashes match. All 390 routed track segments and 14 vias remain unchanged; ground zones were refilled around the revised holes. The temporary QMK checkout is restored to its original tracked source state.

## Physical acceptance still required

Use the existing [hardware test and acceptance guide](uni-v2-kb2040-hardware-test-and-acceptance.md), supplemented by [these revision-specific checks](revision-acceptance.md). No physical PCB, switch, USB hub or Plover session was exercised during implementation. No manufacturing order was submitted.

The combined footprint retains support as a **qualification target** for MX/Alps/Choc, not blanket approval of all switch SKUs. The enlarged round holes remove the short-slot process exception but increase solder volume and lateral clearance: verify pin retention and barrel fill on coupons/small prototypes. Confirm actual headers, M2 hardware, plate heights, keycap travel, USB overmold, BOOT access and underside insulation. Validate ESD/accidental-contact protection in the intended enclosure and leave the module power-protection bypass open.

Switch-specific PCB variants, reduced USB features, and a bare-RP2040 redesign remain optional future product choices, rather than automatic changes to this multi-family prototype. No dedicated new probe copper was added: the existing header and diode pads provide access for this prototype; the fixture contact map is documented below. A production fixture/guarded enclosure still requires its own mechanical qualification.
