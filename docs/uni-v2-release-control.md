# Uni v2 Release Control

## Purpose and scope

This is the controlled release-identity and release-process document for the Uni v2 product (rev A: KB2040 module; rev B: on-board RP2040, where module-specific marks and records below no longer apply): part numbering and revision, fabrication/order specification, USB identity, diode-placement approval, release provenance, the firmware production-release gate, and the end-of-line record. It answers [F-09](uni-v2-design-review-2026-09-22.md), [F-10](uni-v2-design-review-2026-09-22.md), [F-12](uni-v2-design-review-2026-09-22.md), [F-14](uni-v2-design-review-2026-09-22.md), and [F-15](uni-v2-design-review-2026-09-22.md). It does not restate the electromechanical AVL ([`jlcpcb/assembly/electromechanical-avl.json`](../jlcpcb/assembly/electromechanical-avl.json), described in [`docs/uni-v2-electromechanical-bom-and-stackup.md`](uni-v2-electromechanical-bom-and-stackup.md)), the per-unit acceptance procedure ([`docs/uni-v2-kb2040-hardware-test-and-acceptance.md`](uni-v2-kb2040-hardware-test-and-acceptance.md)), or the repaired-carrier acceptance addendum ([`docs/revision-acceptance.md`](revision-acceptance.md)).

## Part numbering and revision scheme

No controlled part-number/revision scheme existed anywhere in this repository before this document (`docs/uni-v2-design-review-2026-09-22.md` F-09: "The physical PCB/plate set lacks a clear product-family/revision pairing mark"). The scheme below is this document's contribution; it does not assert that any specific revision letter or build identifier has already been assigned, because no such value is recorded in the repository.

| Controlled item | Part number pattern | Revision increments on |
| --- | --- | --- |
| Carrier PCB | `UNI2-CARRIER` | any schematic, footprint, or stackup change that requires re-running ERC/DRC/manufacturing checks |
| MX/Choc switch plate | `UNI2-PLATE-MXCHOC` | any mounting-pattern, courtyard, or thickness change |
| Alps switch plate | `UNI2-PLATE-ALPS` | any mounting-pattern, courtyard, or thickness change |
| Backplate | `UNI2-BACKPLATE` | any mounting-pattern, standoff-height, or thickness change |
| Enclosure | `UNI2-ENCLOSURE` | any STL/print revision; no revision may be marked qualified until it passes the fit checks required by `docs/uni-v2-electromechanical-bom-and-stackup.md` (the existing full 3D-printed enclosure is explicitly unqualified per `Case/README.md`) |
| Firmware image set | `UNI2-FW-<protocol>-<device_version>` | any change to `Firmware/rp2040/uni_kb2040/` source, `keyboard.json` `usb.device_version`, or the pinned QMK/toolchain commit recorded in `Firmware/rp2040/builds/manifest.json` |
| Full assembly | `UNI2-ASSY-<carrier-rev>-<switch-family>-<fw-device_version>` | any change to a component of the assembly listed in the engineering-change rule in `docs/uni-v2-electromechanical-bom-and-stackup.md` |

Carrier, plate, and backplate revisions are single uppercase letters starting at `A`. The carrier's revision letter is authoritative only as recorded in the `unisplit_orthosteno.kicad_pcb` title block and exported into `jlcpcb/prototype/main/unisplit_orthosteno-job.gbrjob` `GeneralSpecs.Revision`; the same rule applies to each plate's and the backplate's own `.kicad_pcb`/`-job.gbrjob` pair. At the time of the design review, `unisplit_orthosteno-job.gbrjob` recorded `"Revision": "rev?"` and `"Finish": "None"` (F-09). All four boards and the schematic now carry title blocks naming their part number, revision `A`, and compatible set; the regenerated carrier job file records `"Revision": "A"` and `"Finish": "ENIG"`, and the copper-free plates record `"Revision": "A"`. The rev B carrier package in `jlcpcb/rev-b/` records `"Revision": "B"` and `"Finish": "ENIG"` in `jlcpcb/rev-b/main/unisplit_orthosteno-job.gbrjob`; `jlcpcb/prototype/` remains the rev A package. A regenerated carrier `.gbrjob` with `Revision` equal to `"rev?"` or `Finish` equal to `"None"` is not release-controlled.

### Physical marking

Each fabricated board carries its part number and revision in the exported title block. The rev B carrier additionally prints `UNI2-CARRIER REV B` and `MX / ALPS / CHOC PLATE SET REV A` on `B.Silkscreen`, a `TEST POINTS` legend with `GND 3V3 1V1 5V RST CLK DIO` labels at TP1-TP7, and `RST`/`BOOT` beside SW1/SW2. Rev A's module-orientation graphics (`KB2040 THIS FACE`, `NO PIN 24` and the front `KB2040 ON BACK FACE` instruction) were removed with the module footprint. The build identifier is the release tag recorded by the exporter (`git_describe` in the package `manifest.json`; `jlcpcb/rev-b/manifest.json` for rev B); it is marked on silkscreen only once a tag exists, because a commit cannot contain its own hash. Firmware images are identified by filename and the SHA-256 recorded in `Firmware/rp2040/builds/manifest.json`, not by a physical mark.

## Fabrication and order specification

The carrier, both switch plates, and the backplate are each ordered as 2-layer, 1.6 mm boards, nominal 1 oz (0.035 mm) copper on FR-4, per `jlcpcb/prototype/main/unisplit_orthosteno-job.gbrjob` `GeneralSpecs` (`LayerNumber: 2`, `BoardThickness: 1.6`) and `MaterialStackup` (`Copper Thickness: 0.035`, `Material: FR4`), matching the wording in `jlcpcb/README.md` ("1.6 mm, two-layer, 1 oz FR-4 prototype"). Controlled copper/clearance rules are 0.20 mm copper clearance/track width, 0.30 mm copper-to-edge/NPTH clearance, 0.25 mm hole clearance/spacing, and 0.15 mm via annular width/silk clearance (`jlcpcb/README.md`).

The carrier finish is **ENIG**, recorded in the board stackup (`copper_finish`) and therefore in `GeneralSpecs.Finish`. This is an engineering requirement, not a cosmetic choice: the 17 flat bottom-side test pads are pogo-pin targets, and HASL's domed, uneven surface makes pogo contact resistance and fixture alignment unreliable; ENIG also suits the SOD-123 lands. Solder mask and silkscreen use the supplier's standard green/white. The copper-free plates carry no finish. Changing the finish is an engineering change: update the stackup, re-export, and update the `carrier-pcb` AVL entry.

### Panel and fiducial requirements

The carrier has 29 bottom-side SMT placements (28 diodes and 1 reset switch; `jlcpcb/assembly/approved-parts.json`; `docs/uni-v2-design-review-2026-09-22.md` F-11). The retained requirement is both of the following, not one in place of the other:

1. three local SMD fiducials (`FID1`-`FID3`) on `B.Cu`, placed outside dense artwork, for local vision alignment; and
2. supplier-added panel rails with global fiducials and tooling holes for panelized automated placement, per [JLCPCB's edge-rail and fiducial guidance](https://jlcpcb.com/help/article/how-to-add-edge-rails-fiducials-for-pcb-assembly-order) (cited in `docs/uni-v2-design-review-2026-09-22.md` F-11).

Panel construction (rail width, breakaway tabs, global fiducial placement) is set by the supplier at order time and is not a value this repository controls directly. It must still be approved and archived: the exact supplier CAM output and assembly preview for the panel actually built must be reviewed and retained in the release package for every new panel revision, before that panel is ordered. Do not assume a prior panel's rail/fiducial layout still applies after any board-outline or fiducial change.

## USB identity

`Firmware/rp2040/uni_kb2040/keyboard.json` sets USB identity `vid: "0x2353"`, `pid: "0x0001"`, `device_version` `"3.0.0"` for rev B (on-board RP2040, 16 MiB flash); rev A used `"2.1.0"` after the KB2040 board-configuration fix (see `docs/uni-v2-design-review-2026-09-22.md` F-01), so a host can tell rev A and rev B firmware apart by `bcdDevice`. No serial-number string, and no explicit product/manufacturer descriptor override, is configured anywhere under `Firmware/rp2040/uni_kb2040/`; QMK derives the USB Product and Manufacturer strings from `keyboard.json`'s `keyboard_name` ("The Uni RP2040" from rev B; "The Uni KB2040" for rev A) and `manufacturer` ("The Uni community") fields by default.

This identity is **not** inherited from the upstream mainline QMK keyboard definition. The pinned upstream checkout at `/tmp/qmk_firmware/keyboards/stenokeyboards/the_uni/info.json` (commit `08c662f286ddfd12a985f57b584b02eca5af0ae6`, the same commit recorded as `qmk_commit` in `Firmware/rp2040/builds/manifest.json`) declares `vid: "0x9000"`, `pid: "0x0001"` for the upstream `stenokeyboards/the_uni` keyboard — a different VID from this repository's `0x2353`. The `0x2353:0x0001` identity instead matches this repository's own pre-existing legacy AVR firmware at `Firmware/legacy-avr/the_uni/config.h`, which defines `VENDOR_ID 0x2353`, `PRODUCT_ID 0x0001`, `DEVICE_VER 0x0001`, `MANUFACTURER stenokeyboards`. So `Firmware/rp2040/uni_kb2040/keyboard.json` reuses this project's own legacy local identity, not an upstream-project or USB-IF-issued allocation record.

No allocation, authorization, or uniqueness record for VID `0x2353` exists anywhere in this repository. Shipping a KB2040-based product on this identity requires one of:

- the product owner's explicit confirmation that this project already holds a legitimate, documented right to use `0x2353:0x0001` (e.g. from the history of the legacy `Firmware/legacy-avr/the_uni` firmware) and that using it for the KB2040 target does not create a conflicting-device situation with unrelated hardware that also enumerates as `0x2353:0x0001`; or
- a controlled PID allocation under an owner-controlled VID, or enrollment in an approved shared-VID program (see [USB-IF developer information](https://usb.org/developers), cited in `docs/uni-v2-design-review-2026-09-22.md` F-12, for the process).

This decision is `decision-required` and is not resolved by this document.

### Descriptor policy

Once an identity is confirmed or reallocated, the release must fix and record:

- **Product string**: stable across firmware personalities (Gemini PR / Plover HID / QWERTY / diagnostic) so the host does not see the device change identity when the UF2 changes; currently defaults to `keyboard.json` `keyboard_name`.
- **Manufacturer string**: currently defaults to `keyboard.json` `manufacturer`.
- **Serial number string**: not currently configured. A per-unit serial is required for the end-of-line record below and for host driver-cache disambiguation; add it to the QMK USB descriptor configuration as part of the same change that resolves the VID/PID decision.
- **Interface descriptors**: must remain consistent across the four shipped UF2 variants (`uni_kb2040_default.uf2`, `uni_kb2040_hid.uf2`, `uni_kb2040_qwerty.uf2`, `uni_kb2040_diagnostic.uf2`, per `Firmware/rp2040/builds/manifest.json`) so host-side driver binding does not depend on which personality is flashed.
- **Device-version descriptor**: `bcdDevice`, sourced from `keyboard.json` `usb.device_version` (`3.0.0` for rev B; `2.1.0` for rev A). Bump this on every firmware change that alters host-visible behavior, matching the release sequence in `docs/uni-v2-design-review-2026-09-22.md` F-01's recommended fix ("bump the device/build version").

### Coexistence test matrix

Before shipping, test the following combinations with a legacy Uni device also connected, on each of Windows, macOS, and Linux: (1) legacy Uni and KB2040 Uni plugged in simultaneously and both enumerate correctly; (2) unplug/replug ordering does not swap which device receives host input; (3) OS driver/device cache from a prior legacy-Uni connection does not misidentify the KB2040 unit; (4) Plover (Gemini PR and Plover HID) can select the intended device by port/descriptor when both are present. Record pass/fail per OS and per firmware personality; a `decision-required` VID/PID resolution above may change this matrix's outcome and must be re-run after that resolution.

## Diode placement approval

Before ordering: the supplier's visual placement preview must be approved against the PCB's physical cathode marks — pad 1 / the row net for all 28 diode positions (`jlcpcb/README.md`: "Their cathode stripe must land on pad 1 / the row net"). Placement-file bottom-side rotation values alone do not prove this (`docs/uni-v2-design-review-2026-09-22.md` F-14: "source/CPL consistency alone does not prove how the supplier preview will render the marked cathode").

After receiving the assembled board and before fitting the module and switches: perform first-article band inspection (visually confirm all 28 cathode stripes land on pad 1/the row net) and a diode-direction/matrix test, per `docs/uni-v2-kb2040-hardware-test-and-acceptance.md` section 2 and `docs/revision-acceptance.md` "Assembly and hole qualification".

Retain one known-good, annotated assembly image (showing correct cathode orientation and reset-switch placement) in the controlled release package for every panel/assembly revision.

## Release provenance

A release may be generated only from a clean, tagged commit. "Clean" means no uncommitted or untracked changes to any file the exporter reads (design, footprint, firmware, or script source); a release generated from a dirty tree, as the currently reviewed working tree is (`docs/uni-v2-design-review-2026-09-22.md` F-10: "this was not a clean tagged release"), must be explicitly marked as an engineering build, not a release.

The export process (implemented in `scripts/export_fabrication.py`) must, for every release job:

- record the commit ID and a dirty-tree flag;
- record tool versions (KiCad version, Python interpreter version, and the versions of any other generation tool used);
- record a source hash for every file the release depends on, and an output hash for every generated artifact, in the same shape already used by `jlcpcb/prototype/manifest.json`'s `source_sha256`/`output_sha256`;
- refuse to produce a tagged release from a dirty tree unless the operator passes an explicit override flag, in which case the output must be labeled as an engineering build and excluded from the production release channel;
- re-run ERC, DRC (for every board: carrier, both switch plates, backplate, and any enclosure board), the manufacturing/manufacturability checks, the logical/firmware/assembly-part checks, and the firmware host-side tests (`scripts/test_firmware.py`) inside the same release job, and fail the release if any of them fails — not rely on a prior, separately timed run of those checks.

A release manifest whose recorded source hash for any tracked file does not match that file's hash at generation time must be treated as invalid, per the same logic already applied by `jlcpcb/prototype/manifest.json` (`docs/uni-v2-design-review-2026-09-22.md` F-10: "The prototype manifest records a source hash for `unisplit_orthosteno.kicad_pro` that differs from the currently reviewed project file").

## Firmware release gate

`Firmware/rp2040/builds/manifest.json` and the rev A `Firmware/kb2040/builds/manifest.json` both currently record `"hardware_tested": false`. UF2 files under `Firmware/rp2040/builds/` are not a production release while that field is `false`, regardless of how many host-side or file-based checks have passed (`docs/uni-v2-design-review-2026-09-22.md` F-15: "Users may interpret checked-in UF2 files as production-ready even though the repository explicitly records otherwise").

Flipping `hardware_tested` to `true` requires all of the following to be signed and recorded in the manifest, not merely completed informally:

- the hardware revision (carrier `UNI2-CARRIER` part number/revision, per the part-numbering scheme above) the tests were run against;
- the KB2040 module lot/revision used for testing;
- the F-01 firmware/module-startup test matrix result (`docs/uni-v2-design-review-2026-09-22.md` section 9.1: cold-start count per module lot, VBUS ramp/hub/KVM matrix, temperature range, recovery-path confirmation, settings-retention confirmation);
- the F-08 USB event-queue/resync test result (queue-saturation and dropped-session-event tests, per `docs/uni-v2-design-review-2026-09-22.md` F-08 recommended fix);
- the section 9.4 electrical behavior/resilience results (scope measurements, protocol test matrix, ESD test);
- the toolchain/QMK commit used to build the tested binaries (`Firmware/rp2040/builds/manifest.json` `qmk_commit` and `submodules`);
- the approver's identity and date.

Until all of the above are recorded, treat every UF2 in `Firmware/rp2040/builds/` as a prototype/engineering artifact only, consistent with `docs/uni-v2-kb2040-hardware-test-and-acceptance.md`'s existing framing ("The current manifest explicitly identifies it as `prototype; not hardware-tested`").

## End-of-line record

Every assembled unit must have a signed record, at minimum, of:

| Field | Source |
| --- | --- |
| Serial/lot number | assigned at final test; requires the serial-number USB descriptor described above |
| Carrier PCB part number and revision | `UNI2-CARRIER-<rev>`, per the part-numbering scheme above |
| KB2040 module lot/revision | read from the physical module at assembly; recorded per unit |
| Firmware version/hash | the flashed UF2 filename and its SHA-256 from `Firmware/rp2040/builds/manifest.json` (rev B) or `Firmware/kb2040/builds/manifest.json` (rev A) |
| Test result | pass/fail per the fixture requirements in `docs/uni-v2-design-review-2026-09-22.md` section 9.5 (end-of-line production test), and the applicable sections of `docs/uni-v2-kb2040-hardware-test-and-acceptance.md` and `docs/revision-acceptance.md` |

This table defines the required fields; the physical test record itself is `docs/uni-v2-kb2040-hardware-test-and-acceptance.md`'s "Test record header" and "Signed final test record" tables, which this document does not duplicate.
