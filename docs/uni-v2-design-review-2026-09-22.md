# Uni v2 Design Review

**Review date:** 2026-09-22  
**Primary focus:** PCB schematic, layout, fabrication, assembly, and mechanical integration  
**Secondary focus:** firmware/hardware integration and production readiness  
**Reviewed state:** the modified working tree on branch `feat/kb2040-rp2040-mcu`; this was not a clean tagged release  
**Overall disposition:** **suitable for a controlled prototype build after the firmware board configuration is corrected; not ready for an unrestricted production release**

## 1. Executive summary

No critical schematic-connectivity, copper-routing, or ordinary KiCad DRC error was found. The passive keyboard matrix is internally consistent with the firmware, the carrier has no routed USB high-speed signals, and the present two-layer layout is electrically reasonable for its low-speed function. Automated ERC, DRC, connectivity, assembly-part, manufacturing, and host-side firmware checks all passed on the reviewed files.

Four high-severity release blockers or qualification gates remain:

1. The firmware is built as a generic RP2040 board instead of an Adafruit KB2040. The compiled UF2s use the generic crystal-startup timing and a 2 MiB flash model. The official KB2040 board definition uses a 64× crystal-startup multiplier and 8 MiB flash. This can cause intermittent cold-start or USB-enumeration failure on affected KB2040 hardware and puts persistent storage at the wrong flash offset.
2. The KB2040 carrier connection is an unkeyed, symmetric 2×12 footprint. A wrong-face or mirrored installation can directly connect the module's 3.3 V output to carrier ground.
3. The universal MX/Alps/Choc switch footprint is geometrically plausible and passes file-based checks, but its enlarged shared plated hole and composite locator geometry have not been qualified with actual production switch SKUs. Fit, solder fill, retention, and plate-stack behavior remain physical gates.
4. The hardware acceptance document still describes 28 plated slots, while the current fabrication data has 28 circular plated holes and no plated slots. Following the stale instructions could approve the wrong CAM output or reject the correct one.

The design should not ship with the currently generated UF2 files. After the firmware configuration and stale release documentation are corrected, a small prototype run is appropriate, provided the physical validation plan in section 9 is completed before volume production.

## 2. Severity and confidence conventions

| Severity | Meaning |
|---|---|
| Critical | Likely safety hazard, destructive failure, or pervasive functional failure with no practical containment. |
| High | Release blocker: likely field failure, hardware damage, or an unqualified core mechanical/fabrication feature. |
| Medium | Significant reliability, production, service, compliance, or test risk that should be resolved before volume manufacture. |
| Low | Documentation, metadata, process-hardening, or limited-risk issue. |

Evidence labels used below:

- **Confirmed:** directly demonstrated from the current source, PCB/CAM data, compiled artifact, or an automated check.
- **Conditional:** the risk depends on assembly choices, enclosure construction, host behavior, or an unverified physical property.
- **Physical validation required:** the relevant question cannot be closed from design files alone.

## 3. Scope and methods

The review covered:

- [`unisplit_orthosteno.kicad_sch`](../unisplit_orthosteno.kicad_sch)
- [`unisplit_orthosteno.kicad_pcb`](../unisplit_orthosteno.kicad_pcb)
- [`unisplit_orthosteno.kicad_pro`](../unisplit_orthosteno.kicad_pro)
- custom footprints under [`uni-footprints.pretty/`](../uni-footprints.pretty/)
- plate, backplate, and enclosure sources under [`Case/`](../Case/)
- fabrication and assembly outputs under [`jlcpcb/prototype/`](../jlcpcb/prototype/)
- the KB2040 QMK target under [`Firmware/kb2040/uni_kb2040/`](../Firmware/kb2040/uni_kb2040/)
- generated firmware under [`Firmware/kb2040/builds/`](../Firmware/kb2040/builds/)
- build, design, manufacturing, and firmware checks under [`scripts/`](../scripts/)
- current review, acceptance, and manufacturing documentation under [`docs/`](./)

Checks included schematic/netlist inspection, matrix-to-firmware mapping, native KiCad ERC/DRC, unconnected-net inspection, Gerber/drill parity, manufacturing-rule scripts, assembly BOM/placement consistency, firmware source inspection, host-side firmware tests, UF2/ELF inspection, enclosure/plate registration checks, and comparison with the official Adafruit KB2040 Pico SDK board definition.

This was a design-file review, not a laboratory qualification. No assembled Uni v2 was available for probing, fit checks, environmental testing, ESD testing, or host interoperability testing.

## 4. Verification results that passed

These are important positive findings, but they do not waive the open items later in this report.

### 4.1 Schematic, PCB, and manufacturing checks

- Native KiCad ERC reported **zero errors**.
- Native KiCad DRC for the carrier reported **zero errors** and **zero unconnected items**.
- DRC for the Alps plate, MX/Choc plate, backplate, and enclosure-related boards reported **zero errors**.
- The design checker found **50 nets**, **138 logical pins**, **28 switches**, and a complete matrix-to-firmware mapping.
- Manufacturing checks passed for the current package, including drill classification, footprint courtyards, approved assembly parts, and mounting-pattern consistency.
- Seven regression tests for the design/manufacturing checkers passed.
- Gerber, Excellon, placement, and BOM outputs are present in the prototype package.
- The current main PCB drill output contains no routed plated slots. It contains the intended circular shared switch holes and separate routed NPTH locator features.

### 4.2 Electrical architecture

- The carrier is a passive switch-matrix board. USB D+/D−, RP2040 clocking, regulator switching, and the module's local decoupling remain on the KB2040. This substantially reduces carrier-board power- and signal-integrity risk.
- The carrier uses top and bottom ground pours. For a low-speed scanned keyboard matrix, 0.25 mm signal traces and the current routing are adequate.
- The matrix contains 28 individual 1N4148W diodes. The logical direction is consistent with `COL2ROW`, and cathode/pad 1 is on the row side.
- Reset is connected to ground as expected. The KB2040 `RAW` supply is not distributed on the carrier, avoiding an unintended power-injection path.
- There is no meaningful steady-state thermal load on the passive carrier. Normal thermal behavior is dominated by the KB2040 and enclosure ventilation.

### 4.3 Firmware mapping and basic behavior

- Firmware rows are GP29, GP19, and GP10.
- Firmware columns are GP28, GP27, GP26, GP18, GP20, GP9, GP8, GP7, GP6, GP5, and GP4.
- The pin map and `COL2ROW` direction agree with the schematic/netlist.
- The HID chord path uses a 5 ms deferred action, and the current host-side functional tests pass.
- Source, build-script, and UF2 hashes agree with the current firmware manifest.
- Double-tap reset bootloader entry is enabled in [`Firmware/kb2040/uni_kb2040/config.h`](../Firmware/kb2040/uni_kb2040/config.h).

## 5. Prioritized findings

### F-01 — High — Wrong RP2040 board configuration in all shipped firmware builds

**Affected area:** firmware build configuration, boot reliability, flash geometry, persistent storage, release artifacts  
**Status:** confirmed  
**Evidence:**

- [`Firmware/kb2040/uni_kb2040/rules.mk`](../Firmware/kb2040/uni_kb2040/rules.mk) selects `BOARD = GENERIC_RP_RP2040`.
- The pinned generic Pico SDK board configuration models 2 MiB of flash and leaves the crystal-startup multiplier at 1.
- The official `adafruit_kb2040.h` definition specifies `PICO_XOSC_STARTUP_DELAY_MULTIPLIER 64`, explaining that some KB2040 samples start slowly, and specifies 8 MiB flash.
- Inspection of all four current UF2 variants found the compiled crystal-delay literal `47`, corresponding to multiplier 1. In a diagnostic ELF, `xosc_init` loads `0x2f` at address `0x1000666c`.
- The diagnostic ELF's flash model ends at `0x10200000`, and wear-level storage begins at `0x101FE000`, which is the last 8 KiB of a 2 MiB device. With the KB2040's 8 MiB geometry, the expected storage base is `0x107FE000`.
- [`scripts/build_firmware.py`](../scripts/build_firmware.py) validates UF2 framing and accepts addresses up to the 8 MiB RP2040 range, but it does not assert the selected board, compiled crystal multiplier, linked flash length, or EEPROM base.

**Risk:**

- Some KB2040 units may fail or intermittently fail during cold start, slow power ramps, or USB connection because the external crystal is not given the board-specific startup allowance.
- USB enumeration can appear host-, cable-, temperature-, or unit-dependent, making the fault difficult to reproduce.
- Persistent settings are placed near the 2 MiB boundary rather than at the end of the actual 8 MiB flash. This wastes capacity and can cause settings to appear reset if later firmware corrects the flash geometry without a migration plan.
- The current build validation gives false confidence because it does not detect this board mismatch.

**Recommended fix:**

Use a KB2040-specific board configuration, or define the equivalent constants before Pico SDK headers are evaluated:

```c
#define PICO_XOSC_STARTUP_DELAY_MULTIPLIER 64
#define PICO_FLASH_SIZE_BYTES (8 * 1024 * 1024)
#define PICO_RP2040_B0_SUPPORTED 0
```

Retain a KB2040-compatible W25Q stage-2 boot implementation and flash clock divider. Rebuild all default, HID, QWERTY, and diagnostic variants; bump the device/build version; confirm an effective startup delay of 3008 and an EEPROM base of `0x107FE000`; then perform repeated cold-start and settings-migration tests. Narrow or reorganize the byte-for-byte `config.h` comparison in [`scripts/build_firmware.py`](../scripts/build_firmware.py) so board-specific configuration can be represented deliberately instead of silently blocked.

Add release assertions for:

- selected board identity;
- `PICO_FLASH_SIZE_BYTES == 8 MiB`;
- the linked flash-region end;
- the wear-level/EEPROM base;
- the compiled crystal-startup multiplier;
- stage-2 boot type and flash divider.

**References:** [official Adafruit KB2040 Pico SDK definition](https://github.com/raspberrypi/pico-sdk/blob/d0c5cac430cc955b65efa0e899748853d9a80928/src/boards/include/boards/adafruit_kb2040.h#L18-L21), [flash and stage-2 settings](https://github.com/raspberrypi/pico-sdk/blob/d0c5cac430cc955b65efa0e899748853d9a80928/src/boards/include/boards/adafruit_kb2040.h#L71-L81), and [QMK RP2040 platform documentation](https://docs.qmk.fm/platformdev_rp2040).

### F-02 — High — Unkeyed KB2040 installation can hard-short 3.3 V to ground

**Affected area:** PCB/module interface, assembly, serviceability, protection  
**Status:** confirmed electrical consequence; occurrence depends on assembly  
**Evidence:**

- U1 uses a symmetric, unkeyed 2×12 through-hole carrier connection.
- The intended mapping places module pin 21 on carrier `+3V3` and carrier pad 4 on ground. A wrong-face/mirrored installation maps these together, producing a direct short. Module reset and another ground position are also mis-mapped in this orientation.
- The PCB contains a `kb2040 on this side / smooth side up` instruction, but the footprint is on `B.Cu` while the instruction is on front silkscreen. A user viewing or assembling from the back can still interpret it incorrectly.
- No fuse or series impedance exists between the module's regulated 3.3 V output and the carrier ground plane.

**Risk:**

- Immediate USB overcurrent, module regulator stress, damaged module, hot cable/connector, or a board that appears completely dead.
- Rework and field replacement remain error-prone because the connector mechanically accepts the dangerous orientation.

**Recommended fix:**

- Prefer a mechanically keyed or deliberately asymmetric socket/header pattern.
- If the PCB must remain compatible with the present pin grid, use an assembly fixture that makes reverse insertion impossible and define one blocked/missing pin where electrically feasible.
- Put unmistakable orientation graphics on the actual assembly side: USB direction, pin 1, board face, and component-side silhouette.
- Add a controlled assembly drawing with a rendered module installed in the correct face and orientation.
- Require an unpowered resistance check between 3.3 V and GND before first USB connection.
- Consider a current-limited first-power fixture for prototypes and production test.

### F-03 — High — Universal MX/Alps/Choc switch footprint is not physically qualified

**Affected area:** footprint design, switch selection, solderability, mechanical retention, plate compatibility  
**Status:** physical validation required  
**Evidence:**

- The shared electrical switch hole is now a 2.06 mm circular plated drill in a 2.84 mm land, for a nominal 0.39 mm annulus.
- The footprint also uses alternate-family composite pad/locator geometry and 56 routed NPTH slots of approximately 1.75 × 2.17 mm.
- File-based DRC and manufacturing checks pass, and the former short plated-slot issue has been removed.
- Neither DRC nor CAM inspection demonstrates finished-hole tolerance, barrel fill, pin centering, switch-body seating, pull strength, plate compatibility, or key travel for actual MX, Alps, and Choc parts.
- [`jlcpcb/README.md`](../jlcpcb/README.md) correctly describes the present geometry as requiring sample switch-fit and solder-fill checks.

**Risk:**

- Excessive lateral clearance, skewed switches, poor self-retention during soldering, incomplete barrel fill, excessive solder volume, lifted pads during rework, or weak joints.
- A switch may fit the PCB but bind against the selected plate, keycap, screw hardware, or enclosure.
- Passing one representative switch does not qualify every supplier or family variant.

**Recommended fix:**

- Define exact approved manufacturer part numbers for each supported switch family.
- Order a small coupon or prototype batch using the exact production stack-up and finish.
- Measure finished holes and slots; dry-fit every approved switch SKU; inspect pin force, seating, alignment, and plate engagement.
- Solder representative positions using the planned process, then inspect barrel fill and section samples if moving to volume production.
- Perform switch pull/retention and controlled rework tests.
- Verify plate thickness, plate-to-PCB spacing, stabilizer behavior, keycap travel, and bottom-out clearance for each family.
- For the first volume build, strongly consider a switch-family-specific PCB/plate variant. This removes unusual shared geometry and substantially reduces qualification scope.

### F-04 — High — Acceptance instructions describe obsolete plated-slot geometry

**Affected area:** manufacturing acceptance, incoming inspection, document control  
**Status:** confirmed  
**Evidence:**

- [`docs/uni-v2-kb2040-hardware-test-and-acceptance.md`](uni-v2-kb2040-hardware-test-and-acceptance.md) says the package calls for 28 plated slots and instructs the inspector to verify their plating.
- The current design and [`jlcpcb/README.md`](../jlcpcb/README.md) call for 28 circular 2.06 mm plated holes and **zero plated slots**, plus 56 routed non-plated locator slots.
- The current drill report agrees with the newer description.
- Some generated verification summaries were produced during the earlier geometry and should not be treated as current release authority without regeneration.

**Risk:**

- An inspector may reject correct boards, accept obsolete CAM, or request the fabricator to alter the current design back to an invalid geometry.
- Conflicting release documents make the manufacturing package non-authoritative.

**Recommended fix:**

- Replace every `28 plated slots` statement with the exact current drill requirement.
- Explicitly require 28 circular 2.06 mm plated shared holes, no routed plated slots, and 56 routed NPTH locator slots.
- Mark historic review reports as superseded and keep them outside the release package.
- Regenerate current reports from a clean revision.
- Add a CI/release check that asserts plated-slot count, NPTH-slot count, shared-hole drill/land size, and mounting-hole classification.

### F-05 — Medium-high — Electromechanical BOM and approved vendor list are incomplete

**Affected area:** component selection, purchasing, assembly, mechanical fit, repeatability  
**Status:** confirmed  
**Evidence:**

- [`jlcpcb/assembly/approved-parts.json`](../jlcpcb/assembly/approved-parts.json) controls the 1N4148W diodes and reset switch but does not define the complete product stack.
- There is no single controlled list for the exact KB2040 SKU/revision, module headers or sockets, keyboard switches, plates and material/thickness, M2 screws, standoffs, washers, keycaps, USB cable/overmold, insulating layers, or enclosure revision.
- [`Case/README.md`](../Case/README.md) states assumptions of 2.54 mm insulating module spacing, 12 mm backplate standoffs, and an at-most-8 mm USB plug overmold, and explicitly notes that purchased parts have not verified these dimensions.
- The existing full printed enclosure is explicitly not qualified for this stack.

**Risk:**

- Two builds made from nominally equivalent parts can have different module height, solder-tail exposure, key travel, cable fit, shorting risk, or screw engagement.
- Purchasing substitutions can silently invalidate the mechanical and electrical review.

**Recommended fix:**

Create a controlled top-level electromechanical BOM/AVL containing manufacturer, full part number, approved alternates, revision, critical dimensions, material/finish, and assembly notes for every item. Add a stack-up drawing with datum-to-datum heights, tolerances, screw engagement and torque, insulation requirements, and USB strain-relief envelope. Treat substitutions to headers, sockets, switches, fasteners, plates, cable, or module revision as engineering changes requiring fit revalidation.

### F-06 — Medium — Production test and programming access rely on fine probing and enclosure disassembly

**Affected area:** design for test, programming, recovery, field service  
**Status:** confirmed; production impact depends on volume  
**Evidence:**

- The carrier has no dedicated flat test pads for GND, 3.3 V, reset, rows, or columns.
- [`docs/revision-acceptance.md`](revision-acceptance.md) instructs operators to use insulated fine probes on fitted U1 header or diode pads and warns that these are not flat pogo lands.
- BOOT access is on the module and depends on access through the assembly or removal of the backplate. Normal recovery relies on double-tap reset once runnable firmware is installed.
- The KB2040 carrier interface does not expose a dedicated SWD header.

**Risk:**

- Manual probing is slow, orientation-sensitive, and prone to slips or shorts.
- A non-booting, incorrectly configured, or corrupted unit may require mechanical disassembly for recovery.
- In-circuit fault isolation between module, matrix net, diode, and switch is difficult at production volumes.

**Recommended fix:**

- Add same-side, clearly labeled flat pads for GND, 3.3 V, reset, every row, and every column.
- Keep the pads accessible with module, plate, switches, and enclosure installed; publish a pogo-fixture map.
- Provide an accessible BOOT actuation method or documented non-destructive recovery aperture.
- If SWD-level recovery/debug is a product requirement, choose a module/interface that exposes SWD or redesign around the MCU directly.
- Add a production diagnostic image that reports raw matrix states and shorts/opens independently of the normal HID path.

### F-07 — Medium — ESD and accidental-contact protection are delegated to the module and enclosure

**Affected area:** protection circuitry, EMC/ESD, mounting hardware, enclosure  
**Status:** conditional; physical validation required  
**Evidence:**

- Matrix GPIO and reset reach the carrier without added series resistors, RC filtering, or ESD clamps.
- Six plated carrier mounting holes are connected to digital ground. Metal screws or standoffs therefore become part of the ground/contact system.
- The carrier adds no USB protection because the USB connector and signals remain entirely on the KB2040.
- The KB2040 includes its own USB/power-path provisions, but those do not protect exposed carrier traces, switches, reset access, or grounded mounting hardware from enclosure-level discharge.

**Risk:**

- Contact or air discharge to keys, reset, screws, exposed pads, or cable shield may reset or damage the module or create intermittent matrix behavior.
- Conductive enclosure parts, loose fasteners, or protruding solder tails can short signal or power nets.
- If USB ESD performance is inadequate, it cannot be fixed effectively with parts placed remotely on this carrier; protection must be close to the connector.

**Recommended fix:**

- Define whether mounting hardware is functional ground, shield/chassis, or insulated; do not leave this as an accidental result of plated holes.
- Keep conductive hardware and solder tails within controlled keepouts and add insulation where needed.
- Test the final enclosure and cable assembly to the intended IEC 61000-4-2 use level, including keys, reset, connector shell, screws, plate, and accessible seams.
- If matrix/reset susceptibility is observed, evaluate local series damping/filtering and low-capacitance clamps with scan-timing validation.
- If USB-port ESD fails, use a protected module/receptacle design or add connector-side protection on a revised USB daughterboard/module.

### F-08 — Medium — USB event-queue overflow can bypass HID resynchronization

**Affected area:** firmware error handling, reconnect behavior, report correctness  
**Status:** confirmed code path; host reproduction still required  
**Evidence:**

- The custom reliability patch resynchronizes HID state when a USB session event is dequeued.
- The pinned QMK USB event queue contains 16 entries.
- Queue insertion can fail when full, and relevant ISR callers do not propagate or recover from that failure.
- Therefore an endpoint/session reset can occur without the corresponding resynchronization event reaching the application.
- [`scripts/test_firmware.py`](../scripts/test_firmware.py) directly invokes the resynchronization logic but does not saturate the event queue or test dropped reset/session events.

**Risk:**

- After reconnect, suspend/resume, endpoint reset, or an event storm, the host may retain stale pressed keys or fail to receive the current application state.
- The fault is likely rare and timing-dependent, which makes it a field-support risk.

**Recommended fix:**

- Add an ISR-safe `resync_required` latch that cannot be lost when the queue is full.
- Consume and clear the latch in the main/task context, sending an all-keys-up/current-state synchronization as appropriate.
- Count dropped USB events for diagnostics.
- Add tests that deliberately fill the queue, drop a session event, and verify eventual resynchronization.
- Exercise rapid reconnect, suspend/resume, KVM/hub switching, malformed host timing, Gemini backpressure, and held-key reconnection on hardware.

### F-09 — Medium — Fabrication and firmware release identity is incomplete

**Affected area:** configuration control, traceability, field support  
**Status:** confirmed  
**Evidence:**

- [`jlcpcb/prototype/main/unisplit_orthosteno-job.gbrjob`](../jlcpcb/prototype/main/unisplit_orthosteno-job.gbrjob) reports `Revision: "rev?"` and `Finish: "None"`.
- The schematic, firmware device version, plates, and case files use different or incomplete revision conventions.
- The physical PCB/plate set lacks a clear product-family/revision pairing mark sufficient to prevent old and new carrier/plate combinations from being mixed.
- Orientation and product identity are not encoded in a machine-readable serial/lot scheme.

**Risk:**

- A correct board can be assembled with an incompatible plate or enclosure revision.
- Field reports cannot be reliably mapped back to Gerbers, BOM, firmware, or test results.
- Surface finish may be selected ad hoc at order time and omitted from retained release records.

**Recommended fix:**

- Assign controlled part numbers and revisions to the carrier, each plate, backplate, enclosure, firmware image set, and full assembly.
- Mark part number, revision, compatible family, module orientation, and a compact source/build identifier on physical parts.
- Add a fabrication drawing/order specification with stack-up, copper weight, material, thickness, finish, color, controlled tolerances, panel requirements, and notes.
- Record serial/lot, PCB revision, module revision, firmware version/hash, and test result at end of line.

### F-10 — Medium — Generated manufacturing package is not provably tied to the current source tree

**Affected area:** build provenance, release automation  
**Status:** confirmed  
**Evidence:**

- The prototype manifest records a source hash for `unisplit_orthosteno.kicad_pro` that differs from the currently reviewed project file, while the generated-output hashes agree with the package manifest.
- The working tree contains extensive modified and untracked design, report, firmware, and fabrication files.
- The reviewed state is therefore not a clean immutable release revision.

**Risk:**

- The manufacturing files may be internally self-consistent but not reproducible from the source files a future engineer checks out.
- A later package regeneration can change settings without a clear explanation.

**Recommended fix:**

- Generate release artifacts only from a clean, tagged commit.
- Have the export process record commit ID, dirty-state flag, tool versions, source hashes, command/config version, and every output hash.
- Fail release generation if source changes after export or if any source hash differs from the manifest.
- Re-run ERC, DRC, manufacturing checks, and firmware tests as part of the same immutable release job.

### F-11 — Medium — Assembly fiducial/panel strategy is not explicit

**Affected area:** SMT assembly, panelization, manufacturability  
**Status:** confirmed documentation gap; supplier process dependent  
**Evidence:**

- The carrier has 29 bottom-side SMT placements: 28 diodes and one reset switch.
- No clear local board fiducial set or tooling-hole strategy was identified on the carrier.
- The package does not include a controlled panel drawing or retained supplier-panelization requirements.
- JLCPCB's assembly guidance calls for panel rails/fiducials for reliable automated placement and recommends multiple fiducials.

**Risk:**

- Placement accuracy and vision alignment depend on supplier-added panel features that are not captured in the product record.
- Repeat orders may be panelized differently, affecting yield or component alignment.

**Recommended fix:**

- Add suitable copper/mask fiducials outside dense artwork where practical, or explicitly require and retain supplier panel rails, global fiducials, tooling, and breakaway construction.
- Approve the exact supplier CAM/assembly preview for each new panel revision.
- Add panel and fiducial requirements to the fabrication/assembly drawing.

**Reference:** [JLCPCB edge rails and fiducial guidance](https://jlcpcb.com/help/article/how-to-add-edge-rails-fiducials-for-pcb-assembly-order).

### F-12 — Medium — USB VID/PID ownership and coexistence are not documented

**Affected area:** firmware identity, driver/host interoperability, production compliance  
**Status:** confirmed documentation gap  
**Evidence:**

- [`Firmware/kb2040/uni_kb2040/keyboard.json`](../Firmware/kb2040/uni_kb2040/keyboard.json) uses USB VID/PID `0x2353:0x0001`.
- The same identity is used by legacy local firmware, but the repository does not contain an authorization, allocation, or uniqueness record for the production product.
- Multiple firmware personalities can therefore present the same base device identity unless product/version/interface descriptors are managed carefully.

**Risk:**

- Device collisions, incorrect OS cache/driver association, confusing field diagnostics, and inability to distinguish incompatible firmware generations.
- Possible USB-IF or upstream-project identity/licensing problems if the identifier is not controlled by this product's owner.

**Recommended fix:**

- Confirm and document the legal/organizational right to use the VID/PID.
- Otherwise obtain a controlled PID allocation or use an approved shared-VID program.
- Define stable product, manufacturer, serial, interface, and device-version descriptors.
- Test coexistence and upgrade behavior with legacy Uni devices on Windows, macOS, and Linux.

**Reference:** [USB-IF developer information](https://usb.org/developers).

### F-13 — Low-medium — Alps plate mounting-hole metadata still says M4/4.3 mm

**Affected area:** mechanical documentation, CAD library hygiene  
**Status:** confirmed  
**Evidence:**

- The actual Alps plate holes are 2.2 mm NPTH and align with the M2 carrier pattern.
- Repeated footprint metadata in [`Case/switchplate/Alps/alps-plate.kicad_pcb`](../Case/switchplate/Alps/alps-plate.kicad_pcb) still describes `Mounting Hole 4.3mm, M4, DIN965`, uses `m4` values/tags, and includes an `M4` reference.

**Risk:**

- A future engineer, script, or BOM extractor can select M4 hardware or “correct” the geometry to match stale metadata.
- Mechanical reports may contradict the actual drill data.

**Recommended fix:**

Replace the metadata/footprint identity with an M2/2.2 mm NPTH part, regenerate fabrication outputs, and add a regression check that the footprint description, reference/value, and actual drill agree.

### F-14 — Low-medium — Diode polarity is logically correct but vendor placement rotation remains process-dependent

**Affected area:** SMT assembly, first-article inspection  
**Status:** conditional  
**Evidence:**

- All 28 diodes use the intended 1N4148W/SOD-123 part, and PCB pad 1/cathode connects to the row net.
- Placement data uses a consistent bottom-side rotation.
- Bottom-side rotation and centroid conventions vary among EDA exporters and assembly vendors; source/CPL consistency alone does not prove how the supplier preview will render the marked cathode.

**Risk:**

- A systematic 180° polarity error would cause widespread missing/incorrect keys or ghosting behavior.

**Recommended fix:**

- Approve the supplier's visual placement preview against the PCB cathode marks before ordering.
- Inspect first-article diode bands and run a diode-direction/matrix test before populating expensive module and switch parts.
- Keep one known-good annotated assembly image in the controlled release package.

### F-15 — Low-medium — Firmware artifacts are explicitly not hardware-qualified

**Affected area:** firmware production release  
**Status:** confirmed  
**Evidence:**

- [`Firmware/kb2040/builds/manifest.json`](../Firmware/kb2040/builds/manifest.json) records `"hardware_tested": false`.
- Host-side tests validate selected logic but cannot validate crystal startup, USB electrical behavior, flash persistence under power loss, physical matrix timing, or recovery paths.

**Risk:**

- Users may interpret checked-in UF2 files as production-ready even though the repository explicitly records otherwise.

**Recommended fix:**

- Do not publish these files as a production release.
- After F-01 and F-08 are fixed, execute the firmware qualification plan in section 9 and sign a manifest with hardware revision, module lot/revision, test matrix, results, toolchain/QMK commit, and approver.

## 6. Power integrity, signal integrity, and thermal assessment

### 6.1 Power integrity

The carrier draws negligible continuous power: it contains only switches, diodes, reset, connector pads, and copper. The KB2040 provides regulation, bulk/local decoupling, RP2040 core supply generation, flash supply, oscillator, and USB power entry. No high-current carrier load or fast switched power plane was identified.

Accordingly, there is no evidence that extra carrier bulk capacitance or a wider 3.3 V distribution network is required for normal operation. The dominant power risks are instead:

- the reverse-module hard short in F-02;
- exposed solder tails or metal hardware contacting 3.3 V/GND;
- enclosure-level ESD/reset behavior in F-07;
- USB cable, hub, and slow-ramp behavior combined with the wrong crystal startup setting in F-01.

Physical validation should still monitor module 3.3 V during cold plug, reset, rapid reconnect, simultaneous chords, and worst-case host/hub operation. Check for brownout, repeated boot, or large ground bounce at the farthest matrix points.

### 6.2 Signal integrity

The carrier does not route USB D+/D− or clocks. Matrix signals switch at low frequency, and 0.25 mm traces over/adjacent to ground pours are adequate. No controlled impedance is needed for the present carrier signals.

The practical signal-integrity questions are matrix settling, contact bounce/noise, ESD injection, and firmware scan timing rather than transmission-line behavior. Scope the farthest row/column nodes using the final switch and plate stack, including simultaneous chords and a deliberately noisy switch. Verify that the electrical level settles well within the firmware sampling window and that added protection/filtering, if later introduced, does not delay valid transitions.

### 6.3 Thermal

Normal carrier dissipation is negligible. The module's RP2040, regulator, flash, and USB path are the only material heat sources. A sealed or poorly ventilated printed enclosure could increase module temperature, but the current files do not establish the final enclosure or airflow.

Measure the KB2040 regulator/MCU/flash temperature in the final enclosure at maximum ambient and worst sustained USB/firmware workload. Separately verify that the F-02 reverse-installation fault is prevented mechanically; it should not be treated as a thermal operating case.

## 7. Manufacturability, assembly, and mechanical assessment

### 7.1 What is manufacturable in the current prototype package

- Two-layer, 1.6 mm, nominal 1 oz FR-4 is conventional.
- The current 0.20 mm minimum copper rules, 0.30 mm edge/NPTH clearance rules, 0.25 mm hole spacing, and 0.15 mm via-annulus/silkscreen rules are reasonable for a mainstream prototype supplier, subject to the exact order options.
- 1N4148W in SOD-123 and the reset switch are ordinary assembly parts and match the current BOM/footprints.
- The repaired switch geometry removes the earlier fabricator-specific short plated-slot aspect-ratio issue.
- All six carrier mounting holes register with the present plates; carrier holes are 2.2 mm plated/grounded while plate holes are 2.2 mm NPTH.

### 7.2 Remaining mechanical risks

- The PCB render does not include a complete, installed KB2040 model, so connector, body, header, solder-tail, and cable clearances are not proven in the actual stack.
- The documented 2.54 mm module gap and 12 mm backplate spacing are assumptions, not controlled purchased-part dimensions.
- Screw-head, washer, and standoff bodies must remain within the documented 3.8 mm envelope unless separately checked.
- The full printed enclosure is not qualified. Passing KiCad outline DRC does not prove STL wall, vertical, USB overmold, keycap, or tool-access clearance.
- MX, Alps, and Choc do not share one universal plate-to-PCB distance or key-travel envelope.
- The grounded plated carrier holes must not be countersunk and must have a defined relationship to conductive fasteners/plates.

## 8. Likely failure modes and diagnostic signatures

| Failure mode | Likely symptom | Primary cause/finding | Detection/containment |
|---|---|---|---|
| Intermittent dead unit on cold plug | No USB enumeration; works after replug/warm reset | Generic RP2040 crystal-startup delay, F-01 | Correct board config; cold/slow-ramp testing across module lots and temperature |
| Immediate USB overcurrent/dead board | Host port disables, module warms, 3.3 V collapsed | Reversed/mirrored module, F-02 | Keyed fixture; pre-power resistance test; current-limited first power |
| Settings disappear after firmware update | Defaults restored while keyboard otherwise works | 2 MiB-to-8 MiB storage-base migration, F-01 | Explicit migration/version handling and persistence regression |
| One or more keys intermittent after assembly | Position-sensitive or changes when PCB flexes | Hybrid-hole fit, weak solder fill, switch skew, F-03 | Hole measurement, joint inspection, raw-matrix diagnostic, flex test |
| Entire row or column missing | Multiple keys fail in regular pattern | Header solder, trace/open, wrong module orientation/offset, GPIO config | Row/column test pads and EOL matrix test |
| Ghosting or reverse diode behavior | Chords produce wrong keys or keys only work oddly | Systematic diode reversal, F-14 | Supplier-preview approval and diode-direction test |
| Stuck key after USB reconnect | Host sees a key held until another reset/event | Dropped resync event, F-08 | Queue-saturation tests and non-droppable resync latch |
| Random reset or key burst after touch | ESD-sensitive behavior at screw, key, reset, cable | Protection/enclosure strategy, F-07 | Final-assembly ESD test and grounding/insulation redesign |
| USB plug will not seat or stresses module | Cable overmold collides, connector bends | Uncontrolled stack/cable/enclosure, F-05 | Controlled AVL and full mechanical fit check |
| Plate binds keys or screw contacts keycap | Poor return, scraping, uneven feel | Wrong family stack, oversized hardware | Exact switch/plate/keycap/fastener qualification |
| Correct source cannot reproduce factory files | Hash or geometry mismatch on regeneration | Dirty/uncontrolled release, F-10 | Clean tagged build with source/output manifest |

## 9. Required physical validation before production

### 9.1 Firmware and module startup

- Rebuild with the correct KB2040 settings and verify compiled constants/map addresses.
- Run at least hundreds of cold starts per representative module lot, including long unpowered dwell.
- Test fast and slow VBUS ramps, powered hubs, unpowered hubs, KVMs, USB extension cables, and common host ports.
- Repeat at low, room, and high expected ambient temperatures.
- Confirm double-tap reset, BOOT recovery, failed-image recovery, and recovery with the final enclosure installed.
- Verify settings retention across unplugging, brownout, repeated writes, power interruption during a write, and firmware migration.

### 9.2 PCB fabrication and assembly

- Review the exact supplier CAM view for board outline, PTH/NPTH classification, shared-hole drill, routed NPTH slots, solder mask, annular land, board finish, fiducials, and panel rails.
- Review the exact supplier assembly preview for bottom-side diode polarity and reset-switch orientation.
- Measure finished drill/slot sizes and board thickness from the first article.
- Inspect barrel plating, annular rings, routed-slot quality, solder mask registration, diode joints, and reset alignment.
- Electrically screen for 3.3 V/GND shorts, adjacent header shorts, open rows/columns, and diode direction before fitting the module/switches.

### 9.3 Switch and mechanical stack

- Test each exact approved MX, Alps, and/or Choc SKU; do not qualify by family name alone.
- Record insertion force, seating, lateral play, solderability, barrel fill, switch pull strength, and rework result.
- Assemble the exact plate material/thickness, keycaps, stabilizers, sockets/headers, spacers, screws, washers, backplate, and enclosure.
- Verify solder-tail clearance, insulation, switch-body clearance, key travel/bottom-out, plate flex, PCB warpage, and fastener torque.
- Confirm USB plug insertion/removal loads and overmold clearance do not bend the KB2040 or carrier.
- Confirm BOOT/reset access and nondestructive module removal/replacement.

### 9.4 Electrical behavior and resilience

- Scope the farthest row and column for logic levels, rise/fall/settling, bounce, and simultaneous chords.
- Test every key individually and representative maximum chords with normal HID, HID/Plover, Gemini, and other supported modes.
- Saturate the USB event queue and exercise reconnect, endpoint reset, suspend/resume, KVM/hub switching, held-key reconnect, and Gemini-output backpressure.
- Apply contact and air ESD to keys, reset, USB shell/plug, screws, plates, and enclosure seams at the intended use level; confirm no damage, stuck keys, unexplained reset loops, or settings corruption.
- Measure worst-case KB2040 temperature in the final closed enclosure.

### 9.5 End-of-line production test

The minimum fixture should:

- verify no 3.3 V/GND short before power;
- current-limit first power and record idle current;
- identify firmware version/hash and hardware revision;
- test reset and bootloader entry;
- exercise every row/column and every switch position;
- detect opens, shorts, reversed diodes, and impossible simultaneous activations;
- exercise each shipped firmware protocol/personality;
- verify USB disconnect/reconnect releases all keys;
- record serial/lot, module lot/revision, and pass/fail details.

## 10. Assumptions and missing information

The conclusions above rely on these assumptions:

- The Adafruit KB2040 is the intended and only supported controller module for this revision.
- The reviewed PCB and prototype fabrication directory represent the intended Uni v2 design, despite the dirty working tree.
- The intended board construction is two-layer, 1.6 mm FR-4, nominal 1 oz copper; the fabrication job file does not currently control every one of these order parameters.
- The KB2040 is powered only through its intended USB/power path, and the carrier does not receive power from another external source.
- M2 hardware, the current plate set, and one of the documented switch families are intended.
- Normal use does not intentionally expose bare carrier copper or module pins to the user.

Information missing or not controlled at review time:

- exact production KB2040 purchase SKU, revision range, and module-lot acceptance criteria;
- exact switch manufacturer/part numbers and approved alternates;
- exact header/socket, standoff, screw, washer, plate material/thickness, keycap, cable, and enclosure parts;
- final enclosure solid model and validated assembly stack;
- intended environmental limits, service life, drop/flex/transport requirements, ESD level, and regulatory/compliance targets;
- production quantity, panel strategy, assembly process, acceptable rework, and inspection class;
- confirmed USB VID/PID ownership/allocation;
- a clean tagged release commit tying source, firmware, fabrication outputs, and documentation together;
- physical test records for any assembled Uni v2 prototype;
- formal firmware migration policy for persistent settings and bootloader compatibility.

## 11. Recommended release sequence

1. Correct the KB2040 board configuration and extend the binary/map assertions.
2. Correct the stale plated-slot acceptance text and Alps M4 metadata.
3. Decide and implement the controller-orientation poka-yoke; at minimum, improve assembly-side marking and mandate the resistance/current-limited power checks.
4. Freeze the exact electromechanical BOM/AVL and stack-up drawing.
5. Add production-oriented test pads/BOOT access if the intended volume justifies a fixture.
6. Resolve USB identity and establish part/revision markings.
7. Generate a clean, tagged, reproducible prototype release and approve supplier CAM/assembly previews.
8. Build a small first article lot and complete all section 9 tests for every supported switch/plate variant.
9. Fix any physical qualification result, regenerate the release, and repeat affected tests.
10. Only then mark the firmware manifest hardware-tested and authorize a larger production lot.

## 12. Final disposition

The core electrical carrier design is substantially sound: matrix connectivity, diode direction, firmware pin mapping, passive-board power behavior, low-speed signal routing, and ordinary fabrication rules all check out. The most urgent defect is in firmware board selection, not in the matrix schematic. The most serious hardware risks are assembly orientation and unqualified universal switch mechanics.

The present design is appropriate for a **small, controlled engineering prototype** once F-01 and F-04 are fixed and F-02 is contained by an explicit assembly method. It is **not production-ready** until the switch footprint and complete mechanical stack have been physically qualified, release provenance and BOM control are established, recovery/test access is addressed for the intended volume, USB/ESD behavior is validated, and the firmware is signed off on real KB2040 hardware.
