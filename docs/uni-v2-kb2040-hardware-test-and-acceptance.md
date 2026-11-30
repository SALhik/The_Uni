# Uni v2 KB2040 Prototype Hardware Test and Acceptance Guide

## Purpose and scope

This is a practical acceptance procedure for one assembled Uni v2 KB2040 prototype keyboard. Use it after receiving a board from the current fabrication package and before treating the prototype as suitable for further evaluation.

This board is a **prototype**. The current manifest explicitly identifies it as `prototype; not hardware-tested`. KiCad DRC/ERC, schematic/PCB parity, logical matrix checks, firmware builds, and file hashes are useful file-based checks; they do **not** prove physical PCB reliability, solder quality, switch fit, USB behavior, debounce performance, enclosure fit, or steno reliability. This procedure does not claim that any board has been hardware-tested.

**Firmware qualification status:** this guide covers the rev A KB2040 carrier. The UF2 files in `Firmware/kb2040/builds/` are the rev A builds (sources unchanged from commit `2f6d630`, rebuilt on QMK `261e936c` with `scripts/build_firmware.py --revision A`): `device_version` 2.1.0 with the Adafruit KB2040 board configuration (`PICO_XOSC_STARTUP_DELAY_MULTIPLIER 64`, 8 MiB flash, `PICO_RP2040_B0_SUPPORTED 0`) and an EEPROM/wear-level base of `0x107FE000`. The rev B builds in `Firmware/rp2040/builds/` (`device_version` 3.0.0, 16 MiB flash, wear-level base `0x10FFE000`) must not be used for a rev A acceptance record. `Firmware/kb2040/builds/manifest.json` records `"hardware_tested": false`. These files are not a production release until the firmware qualification plan in [the design review](uni-v2-design-review-2026-09-22.md) section 9 is executed and a manifest is signed off with hardware revision, module lot/revision, test matrix, results, toolchain/QMK commit, and approver. Any acceptance record produced with these files must cite the exact firmware build hash (SHA-256) recorded in that manifest for the flashed UF2.

**Superseded verification summaries:** any hardware-test or acceptance report generated against the earlier 28-plated-slot geometry does not reflect the current design and must not be used as release authority. Regenerate all verification reports from the current revision — 28 circular 2.06 mm plated shared switch holes, zero plated slots, 56 routed non-plated NPTH locator slots, and 6 plated 2.2 mm mounting holes — before treating them as current.

Record observations as they occur. A blank field is not a pass. Do not bypass a stop condition by changing firmware or repeatedly reconnecting USB; first identify and document the condition.

## Test record header

Complete this before beginning. Attach photos of the received PCB, diode side, module mounting, and any defect.

| Field | Record |
| --- | --- |
| Board ID or order identifier | |
| Tester and date | |
| PCB supplier and order reference | |
| Current package used | `jlcpcb/prototype/` |
| `manifest.json` status and hash checked | |
| Selected switch SKU (manufacturer, exact part number) and plate | family, exact SKU, and switch-qualification result from section 3; plate used |
| KB2040 source and revision | |
| Headers or sockets and spacer used | |
| USB-C cable and host computer/OS | |
| Plover version and configuration | |
| Firmware UF2 filename and SHA-256 | |
| Ambient conditions or setup notes | |

## 1. Prepare the test setup

1. Work on an insulated, dry surface with adequate lighting. Disconnect USB before measuring resistance, continuity, soldering, moving the module, or changing wiring. Avoid metal debris, conductive work surfaces, and loose hardware under the PCB. If anything becomes hot, smells abnormal, or shows damaged insulation, unplug USB immediately.

2. Gather the following:

   - A multimeter with resistance, continuity, and diode-test modes.
   - A known-good USB-C **data** cable and a known-good computer USB data port. A charge-only cable is not a valid test item.
   - A computer with Plover installed.
   - The selected switches and keycaps.
   - A KB2040, suitable through-hole headers or sockets, and an insulated spacer.
   - Optional magnification for solder joints, plating, and diode markings.

3. Use only [`jlcpcb/prototype/`](../jlcpcb/prototype/) for this prototype. Do not use the legacy [`jlcpcb/gerber/`](../jlcpcb/gerber/) directory, historical assembly inputs, or old enclosure outputs as the build authority. The current package includes the PCB Gerbers, separate plated and non-plated routed drill data, assembly files, and [`manifest.json`](../jlcpcb/prototype/manifest.json).

4. Stage all three current firmware files from [`Firmware/kb2040/builds/`](../Firmware/kb2040/builds/). Record the exact filename and SHA-256 from [`Firmware/kb2040/builds/manifest.json`](../Firmware/kb2040/builds/manifest.json) each time one is flashed.

   | Firmware | File | Use in this procedure |
   | --- | --- | --- |
   | QWERTY/NKRO test | `uni_kb2040_qwerty.uf2` | Flash first. It assigns a distinct ordinary key to every physical position and enables NKRO for matrix testing. |
   | Gemini PR | `uni_kb2040_default.uf2` | Test serial Plover workflows. In Plover, select **Gemini PR** and the keyboard serial port. |
   | Plover HID | `uni_kb2040_hid.uf2` | Test Plover 5.1.0 or newer HID workflows. In Plover, select **Plover HID**; no serial-port selection is required. |

   Do not flash the historical AVR `Firmware/legacy-avr/the_uni_qwerty.hex` or official Uni v4 UF2 downloads to this PCB: they are not the KB2040 firmware for this GPIO wiring.

**Pass:** Required tools, current prototype files, and all three UF2 files are available; the test record is started.  
**Fail / stop:** The board/package identity is uncertain, the cable is not known to transfer data, or only legacy firmware/fabrication files are available. Resolve that before assembly or power.

## 2. Inspect the received PCB and assembled passive parts

1. Compare the received package with [`jlcpcb/prototype/manifest.json`](../jlcpcb/prototype/manifest.json). Confirm that it identifies the current package as a prototype and record the manifest fingerprint or the verification method used. Confirm the expected main board package is `main-gerbers.zip`; do not infer revision identity from a legacy filename.

2. Under good lighting, inspect both PCB sides before installing the module or switches. Check:

   - Board outline, cutouts, and edges for chips, delamination, warpage, or incomplete routing.
   - Every switch footprint for the shared circular hole and the two locator slots. The current package specifies 28 circular 2.06 mm plated shared switch holes in 2.84 mm copper lands (one per switch, 0.39 mm nominal annulus) and 56 routed non-plated NPTH locator slots of approximately 1.75 x 2.17 mm (two per switch). There are no plated slots anywhere on this package. Measure a sample of the circular holes for finished diameter and confirm continuous barrel plating; confirm each locator slot is a clean, unplated routed slot with no copper bridging, partial plating, or debris.
   - The 6 plated 2.2 mm carrier mounting holes. Confirm plating is continuous on a sample. The remaining plated classes in `main/drill-report.txt` are the 23 x 1.092 mm U1 header holes (position 24 is deliberately undrilled), the 56 x 1.2 mm and 56 x 1.47 mm alternate-family switch holes, and 31 x 0.4 mm vias (17 of them feed the test pads); check each class's count against the drill report. Reject a board with a hole at U1 position 24 (`NO PIN 24` on the back silkscreen): it has lost the orientation key.
   - The 17 flat bottom-side test pads (`GND 3V3 RST R0-R2 C0-C10`) and 3 fiducials: exposed ENIG copper with no mask sliver or silkscreen on the pad, and no drilled hole in any test pad or fiducial.
   - Annular copper, solder mask coverage, silkscreen legibility (including the `KB2040 THIS FACE`, `USB` arrow and `PIN1` marks inside the U1 outline on the back), exposed copper, lifted pads, scratches through traces, and contamination.
   - Diode and reset-switch locations for missing, shifted, cracked, tombstoned, or visibly bridged parts.

3. Verify diode polarity by the **physical cathode stripe**, not by the bottom-side rotation number in a placement file. For every diode, visually confirm that the cathode stripe is on **pad 1 / the row net / the marked side**. Bottom-side rotation values alone are insufficient because an assembler library may use a different convention. Record the count inspected: `____ / 28`.

4. Perform the mandatory visual orientation check before soldering headers or sockets: compare the KB2040 position against the `B.Silkscreen` orientation graphics (module face outline, USB-connector direction arrow, and pin-1 marker). The KB2040 must be fitted with its components facing away from the carrier, on the carrier's `B.Cu` side, with its USB connector pointing in the direction marked on the silkscreen. Reject any assembly that is mirrored, rotated, or component-side-down relative to these markings.

**Pass:** Board identity matches the current prototype package; no physical defect is found; the 28 circular shared holes and 6 mounting holes show continuous plating and the 56 locator slots are confirmed unplated and clean; all 28 diode cathode stripes are visually confirmed on pad 1/the row net; reset placement and module orientation match the `B.Silkscreen` orientation graphics.
**Fail / stop:** Any missing or damaged copper, plating found on a locator slot (locator slots must be unplated), a circular shared hole or mounting hole with incomplete or missing barrel plating, diode polarity uncertainty, shifted reset switch, or an orientation conflict with the `B.Silkscreen` orientation graphics. Photograph the defect and obtain a replacement, rework plan, or fabricator disposition before proceeding.

## 3. Verify mechanical fit before soldering

1. Select the plate appropriate to the switch family: MX/Choc or Alps. The hybrid footprint retains geometric support for MX, Alps, and Choc, but physical fit is unverified until this dry-fit. Do not assume a shared plate-to-PCB stack height across switch families.

2. Dry-fit representative switches first, then every chosen switch position, in the repaired hybrid footprints. Confirm that electrical pins and locator features enter their intended holes/slots without forcing, bending, scraping plating, or lifting the PCB. Confirm switch body seating, plate alignment, and access for soldering. Do not enlarge a hole or slot as a test workaround without documenting it as a failure.

3. Dry-fit the KB2040 with **through-hole headers or sockets only** and an insulating spacer. Do **not** mount the KB2040 flat by soldering its castellated edges to the carrier PCB. The carrier is keyed: U1 position 24 (module pin RAW, unused) has no hole. With headers soldered to the carrier, remove module header pin 24 before fitting. With a socket, the socket's position-24 cavity must also be physically blocked so no pin can enter it; an open or missing socket position defeats the key. Then confirm the module seats only with its components facing away from the carrier and USB toward the top edge; mirrored, end-reversed, or both each put a present pin over the blocked position. Never enlarge, drill, or bypass position 24, and do not refit a full 12-pin strip on that side.

4. With the module, selected plate, and back plate or proposed enclosure held in their intended stack, verify and record:

   - Header/socket clearance and no shorting contact between the KB2040 and carrier/back plate.
   - Insulating spacer presence and clearance for solder tails.
   - Back-plate clearance and removability.
   - USB-C plug insertion and cable-overmold clearance without bending the module or PCB.
   - Continued physical access to the KB2040 **BOOT** button. It is the recovery path when firmware cannot start.

5. Treat the existing printed enclosure as **not qualified**. Its STL variants, header choices, and cable choices do not establish a fit. Dry-fit the exact printed enclosure, headers, spacer, and cable before relying on it. The documented open-sided sandwich allowance is an assembly target, not proof that a purchased header or cable fits.
6. Qualify each exact switch SKU (manufacturer and full part number, not the MX/Alps/Choc family name alone) before it is used in a shippable assembly: dry-fit, measure finished hole/slot dimensions for that SKU's pins, solder representative units and inspect barrel fill, perform a pull/retention test, perform a controlled rework cycle, and confirm plate engagement and full keycap travel. Record every result against the exact SKU in the test record. Passing one SKU does not qualify its family or any other SKU in the same family. A SKU without a complete, passing record for every check above is not shippable.

**Pass:** Chosen switches, plate, module mounting, spacer, USB cable, back plate, and BOOT access all fit without force or interference; header pin 24 is removed and the module cannot seat in any orientation except the marked one; every installed switch SKU has a complete, passing qualification record.
**Fail / stop:** Any forced switch seating, module contact risk, inaccessible BOOT button, cable/overmold collision, loose header, enclosure interference, a module that seats in more than one orientation, a drilled or bypassed position 24, or any installed switch SKU without a complete, passing qualification record. Stop and classify it as a switch-fit, mounting, orientation, switch-qualification, or enclosure-clearance issue before soldering.

## 4. Perform unpowered electrical checks

Perform these checks with the USB cable disconnected. Record the meter mode, probe points, and actual displayed reading. Do not use a continuity beep alone as a quantitative measurement.

1. Inspect for solder bridges and loose debris once more. Measure between each accessible USB/power rail and ground, including a dedicated **+3V3-to-GND** measurement. Use the rail labels and schematic/test points actually present on the board; do not guess a net from component location. The expected condition before power is **no hard short** to ground. The +3V3-to-GND measurement is mandatory before every first USB connection to a newly assembled or reworked module: a short or a near-zero reading is a reject condition consistent with a reversed or mirrored KB2040 (see the orientation check in section 2); do not connect USB until the cause is found and corrected. A meter may show a changing value while capacitors charge; wait for it to settle and record what occurs.

2. Check the external reset switch. With probes on its two switch terminals, it should show continuity only while pressed and an open circuit when released. If board topology makes direct terminal probing ambiguous, verify against the reset and ground nets identified in the current schematic instead.

3. Spot-check matrix isolation and diode direction. With no switch pressed, probe several row-to-column intersections across all three rows and both sides of the board. They should not show an unexpected permanent continuity path. At selected installed diodes, use diode-test mode in both polarities: the reading should be direction-dependent and consistent with cathode on pad 1/the row net. Compare like-for-like diode readings rather than inventing an acceptance voltage absent from the design documentation.

4. This is a **spot check**, not proof of every steno chord. A multimeter cannot reproduce firmware scan timing, simultaneous presses, debounce, USB transport, or Plover behavior. Complete the powered individual-key and chord procedures below.

| Check | Probe points or method | Measured result | Expected result | Pass / fail |
| --- | --- | --- | --- | --- |
| +3V3 rail to GND (mandatory before first USB connection) | | | No hard short; a short or near-zero reading is a reject — suspected reversed/mirrored KB2040 | |
| Other accessible power rail to GND | | | No hard short; note settling behavior | |
| Reset released | | | Open circuit | |
| Reset pressed | | | Continuity | |
| Matrix spot check 1 | Row ___ to column ___, no key pressed | | No permanent continuity | |
| Matrix spot check 2 | Row ___ to column ___, no key pressed | | No permanent continuity | |
| Diode orientation spot check 1 | Reference ___; both diode-test polarities | | Direction-dependent, consistent with row cathode | |
| Diode orientation spot check 2 | Reference ___; both diode-test polarities | | Direction-dependent, consistent with row cathode | |

**Fail / stop:** A rail short (a short or near-zero +3V3-to-GND reading is an automatic reject indicating a suspected reversed or mirrored KB2040), unexpected permanent row/column connection with no key pressed, reset that is permanently closed or never closes, or a diode reading inconsistent with its physical stripe. Do not connect USB until the cause is isolated and corrected.

## 5. First power-up and recovery checks

1. Perform the first power-up through a **current-limited source**: a USB current/power meter with an adjustable or fixed current limit, or a current-limited bench supply feeding the cable, set no higher than the KB2040's expected idle draw plus margin. Place the board on the insulated surface with no loose metal beneath it. Use the known-good USB-C **data** cable and known-good host port only once the current-limited first power-up below has passed. Keep the connector, module, and solder joints visible during the first connection. Record the observed idle current for this unit; establish and record the expected idle-current window for the firmware/hardware revision and treat a reading at or near the current limiter's threshold, a rail collapse, or a large deviation from the recorded window as a reject condition.

2. Enter the initial bootloader with the physical KB2040 **BOOT** button: hold BOOT while plugging in USB. The host should expose `RPI-RP2`. Copy `uni_kb2040_qwerty.uf2` to that volume. Record the exact binary hash.

3. The board should reconnect automatically after the UF2 copy. Verify that the QWERTY keyboard enumerates in the operating system and can send input to a plain text field. Record the observed device name/port behavior if available; do not treat a build manifest as proof of live enumeration.

4. Test the external reset recovery path: press the external reset switch twice within 500 ms. Verify that `RPI-RP2` appears, then return to the QWERTY UF2. This test is valid only after compatible firmware is installed.

5. Test Bootmagic recovery: hold the top-left physical key while connecting USB. Record the result and, if settings were changed by earlier firmware, use Bootmagic to clear saved settings and restore defaults as needed. Physical BOOT remains the fallback if the firmware does not start.

| Check | Expected result | Observed result | Pass / fail |
| --- | --- | --- | --- |
| Current-limited first power-up idle current | Idle current within the recorded expected window for this firmware/hardware revision; no rail collapse | | |
| BOOT held during USB connection | `RPI-RP2` appears | | |
| QWERTY UF2 copied | Board reconnects automatically | | |
| USB enumeration | Keyboard is visible and sends input | | |
| External reset double-tap | `RPI-RP2` appears | | |
| Bootmagic at USB connection | Recovery/default-setting behavior is observed and recorded | | |
| Physical BOOT fallback | Still accessible after final mechanical stack | | |

**Fail / stop:** Unexpected heating, smoke/odor, repeated or intermittent USB disconnects, a board that does not enumerate, a missing bootloader volume, behavior that changes when the cable is touched, or an idle current at/near the current limiter's threshold or far outside the recorded expected window. Unplug USB, record conditions, and inspect the assembly rather than continuing repeated power cycles.

## 6. Test the matrix and every switch with QWERTY firmware

Use the QWERTY/NKRO UF2 for this entire section. Open a simple text field or key-event viewer that makes repeated output visible. Test the listed physical position one at a time. The coordinate follows the firmware layout as `row,column`; it is included to distinguish the 28 physical matrix positions, not to prescribe a keycap legend.

1. Press and release each position once. Confirm exactly the expected ordinary key appears and no extra key appears.

2. For each position, perform a repeat test: several slow presses, several rapid presses, and one held press/release. Record chatter (multiple unwanted outputs), bounce-like behavior, missed press, stuck/held output, or a wrong key. Pay particular attention to both number keys and all four asterisk positions: `r0c4`, `r0c5`, `r1c4`, and `r1c5`.

3. Test representative simultaneous and overlapping chords, including adjacent keys in a row, left/right combinations, number key with asterisk key, and combinations that share/release one key while another remains held. The QWERTY build should report the intended simultaneous ordinary keys without phantom, stuck, or missing keys. This is also a check of NKRO behavior in the test build.

4. Do **not** change the configured 5 ms debounce merely because one press looked suspicious. First record a reproducible pattern, exact key position, switch, cable/host, firmware hash, and test method. Then determine whether the cause is switch, soldering, matrix, USB noise, or firmware before evaluating a debounce change.

| # | Matrix position | Expected QWERTY key | Observed result | Repeat test result | Pass / fail |
| ---: | --- | --- | --- | --- | --- |
| 1 | r0c0 | Q | | | |
| 2 | r0c1 | W | | | |
| 3 | r0c2 | E | | | |
| 4 | r0c3 | R | | | |
| 5 | r0c4 | T; asterisk position 1 | | | |
| 6 | r0c5 | Y; asterisk position 2 | | | |
| 7 | r0c6 | U | | | |
| 8 | r0c7 | I | | | |
| 9 | r0c8 | O | | | |
| 10 | r0c9 | P | | | |
| 11 | r0c10 | [ | | | |
| 12 | r1c0 | A | | | |
| 13 | r1c1 | S | | | |
| 14 | r1c2 | D | | | |
| 15 | r1c3 | F | | | |
| 16 | r1c4 | G; asterisk position 3 | | | |
| 17 | r1c5 | H; asterisk position 4 | | | |
| 18 | r1c6 | J | | | |
| 19 | r1c7 | K | | | |
| 20 | r1c8 | L | | | |
| 21 | r1c9 | ; | | | |
| 22 | r1c10 | ' | | | |
| 23 | r2c2 | 1; number key 1 | | | |
| 24 | r2c3 | C | | | |
| 25 | r2c4 | V | | | |
| 26 | r2c5 | N | | | |
| 27 | r2c6 | M | | | |
| 28 | r2c7 | 2; number key 2 | | | |

**Pass:** Every position produces its expected distinct QWERTY key; repeat, hold, rapid-press, and representative chord checks show no reproducible incorrect, missing, duplicated, or held output.  
**Fail / stop:** Any wrong mapping, non-responsive key, duplicate/chattering output, unexpected key in a chord, or stuck key. Stop test escalation on that board until the failure is documented and the assembly/matrix cause is assessed.

## 7. Test steno protocols in Plover

Complete the QWERTY matrix test first. In each protocol test, use Plover paper tape and record the exact configuration, Plover version, UF2 hash, operating system, and cable. Test individual keys first, then complete strokes. Use only key names/layout information supported by the current firmware; do not invent a translation result as a hardware acceptance target.

1. Flash `uni_kb2040_default.uf2` using a verified recovery path. In Plover, select **Gemini PR** and select the keyboard's serial port. Test individual keys, complete strokes, release behavior, representative adjacent/overlapping chords, a number-bar stroke using each number key, USB reconnect, and paper-tape output.

2. Flash `uni_kb2040_hid.uf2`. Use Plover **5.1.0 or newer** and select **Plover HID**. Do not select a serial port. Repeat the same tests and record paper-tape output.

3. Interpret behavior correctly: **Plover HID reports held keys**, so paper tape and Plover should reflect press/hold/release state. **Gemini PR sends completed strokes**, so output is expected when the stroke is completed rather than as individual keys remain held. Different protocol timing is not itself a failure; an incorrect, missing, extra, stuck, or unrecovered stroke is.

| Test item | Gemini PR expected behavior | Plover HID expected behavior | Gemini result | HID result | Pass / fail |
| --- | --- | --- | --- | --- | --- |
| Plover connection | Selected serial port connects | Plover HID machine connects; no serial port needed | | | |
| Individual-key input | Key contributes to completed stroke | Held key is reported while pressed | | | |
| Complete simple stroke | One completed stroke in paper tape | Correct held/released state and completed stroke in paper tape | | | |
| Hold then release | Stroke completes on release sequence | Hold state clears on release; no stuck key | | | |
| Adjacent/overlapping chords | Correct grouped completed strokes | Correct held/released groups; no ghost/stuck key | | | |
| Number-bar with number key 1 | Correct completed stroke | Correct held/released result | | | |
| Number-bar with number key 2 | Correct completed stroke | Correct held/released result | | | |
| All four asterisk keys | Each is recognized in representative stroke(s) | Each is recognized in representative held/released stroke(s) | | | |
| USB reconnect | Plover reconnects and later strokes are correct | Plover reconnects and later held/released state is correct | | | |
| Paper tape | Matches observed input/stroke grouping | Matches observed held/released behavior and stroke grouping | | | |

**Protocol-specific failure criteria:**

- **Gemini PR:** Plover cannot open the selected serial connection; completed strokes are absent, malformed, duplicated, or split unexpectedly; reconnect requires unexplained reconfiguration; or a key/chord fails after QWERTY passed.
- **Plover HID:** Plover 5.1+ cannot recognize the HID machine; a held key is not shown while held, remains reported after release, creates a phantom key, or reconnect leaves a stuck state; or a key/chord fails after QWERTY passed.

**Fail / stop:** A reproducible protocol-specific failure, or any steno behavior that contradicts a passing QWERTY test without an identified Plover configuration cause. Preserve paper-tape output and configuration details before changing firmware or settings.

## 8. Perform adjustable prototype reliability screening

This is prototype screening, not production qualification. The following durations and repetition counts are intentionally adjustable; they are not production quantities, reliability thresholds, or evidence of long-term reliability. Record the selected duration/sample and why it was chosen.

1. For at least several minutes, repeatedly type and chord using the selected steno protocol. Include number-bar use, all four asterisk keys, adjacent and overlapping chords, held/released behavior, and normal changes in typing pace.

2. Reconnect USB repeatedly, exercise reset/bootloader recovery repeatedly, and gently move the cable and plug within normal use. Do not twist the connector, strain-relieve by pulling the PCB, or intentionally damage the prototype.

3. During and after the screening, inspect for intermittent matrix behavior, electrical noise or chatter, USB instability, hot components, loose headers/sockets, switch movement, and cable/enclosure interference.

4. For every failure, record the conditions, firmware version and hash, cable, computer/OS, Plover version, protocol/configuration, board ID, exact sequence to reproduce, paper-tape/log evidence, and any photos. Record whether the condition occurs after a cold reconnect, after reset, only with an enclosure fitted, or only with a particular cable/host.

| Screening activity | Chosen duration or repetitions | Observations | Pass / fail |
| --- | --- | --- | --- |
| Repeated typing/chording | | | |
| USB reconnects | | | |
| Reset/bootloader recovery cycles | | | |
| Normal cable movement | | | |
| Mechanical reinspection after screening | | | |

**Pass:** No reproducible intermittent matrix, USB, thermal, mechanical, or clearance fault appears under the documented screening conditions.  
**Fail / stop:** New heat, disconnects, chatter, loose hardware, switch movement, or interference. Stop using the board under power if an electrical or thermal fault is suspected.

## 9. Decide disposition and escalate failures

### Safe to continue prototype evaluation

Mark the board **safe to continue prototype evaluation** only when the individual electrical, mechanical, USB, QWERTY matrix, recovery, Gemini PR, Plover HID, and selected prototype-screening checks have passed with a complete record. This means the tested specimen can continue evaluation under the documented conditions. It does **not** qualify the design for production or prove all units will behave the same way.

### Approved for larger fabrication

Do not mark the design **approved for larger fabrication** merely because file-based DRC/build checks passed or a board powers on. Before considering a larger order, require all electrical, functional, recovery, protocol, mechanical, and screening checks above to pass on the assessed prototype(s), and require fabricator CAM confirmation that the 28 circular 2.06 mm plated shared switch holes, the 56 unplated routed NPTH locator slots, and the 6 plated 2.2 mm mounting holes are retained exactly, with zero plated slots. Require a complete, passing switch-qualification record (section 3) for every switch SKU used; an unqualified SKU blocks fabrication approval regardless of other results. Resolve all open defects and record the actual prototype evidence and any design change.

### Concise failure triage

| Likely class | Typical evidence | First containment action |
| --- | --- | --- |
| Suspected assembly issue | Solder bridge, reversed/missing diode, poor joint, loose header, contamination | Unplug; photograph; inspect against placement/polarity; rework only with a documented plan. |
| PCB fabrication issue | Missing/damaged plating, wrong routed slot, broken trace, board/package mismatch | Preserve photos and order data; compare to `jlcpcb/prototype/` and request fabricator review. |
| Switch-fit issue | Switch or locator pin requires force, does not seat, plate geometry conflicts | Stop insertion; record switch/plate model and position; do not enlarge features casually. |
| Firmware or configuration issue | QWERTY passes but Plover connection/protocol fails, or behavior follows a particular UF2/configuration | Preserve firmware hash, Plover settings, port/machine selection, and paper tape before changing software. |
| Enclosure or clearance issue | Cable, back plate, headers, BOOT access, or printed case interferes | Use the open test stack; document exact enclosure/header/cable combination and revise only after fit evidence. |

## Signed final test record

| Field | Final record |
| --- | --- |
| Board ID | |
| Date | |
| Tester | |
| Prototype package and manifest checked | |
| Firmware binary filename(s) and SHA-256 hash(es) | |
| KB2040 source/revision; headers/sockets; spacer | |
| Switches, plate, back plate/enclosure used | |
| Test environment: cable, host/OS, Plover version, Plover configuration | |
| Electrical test summary | |
| QWERTY matrix and chord summary | |
| Gemini PR and Plover HID summary | |
| Recovery and USB screening summary | |
| Mechanical and enclosure observations | |
| Failures and exact reproduction steps | |
| Corrective action or escalation owner | |
| Final disposition | Safe to continue prototype evaluation / Not accepted / Hold for rework / Evidence for larger-fabrication review |
| Tester signature | |
| Reviewer signature, if used | |

The signature records the tested board and conditions only. It does not convert CAD/firmware build checks into physical reliability evidence or make an untested board production-qualified.
