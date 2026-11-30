# Acceptance additions for the repaired Uni v2

Use with the [prototype acceptance guide](uni-v2-kb2040-hardware-test-and-acceptance.md). Record the PCB fabrication manifest hash and the flashed firmware UF2 SHA-256 exactly as recorded in the rev A `Firmware/kb2040/builds/manifest.json` (sources from `2f6d630`, rebuilt on QMK `261e936c`; firmware identity `device_version` 2.1.0, Adafruit KB2040 board configuration, EEPROM/wear-level base `0x107FE000`; `Firmware/rp2040/builds/` holds rev B 3.0.0 images, which are not for this carrier) with each result. These firmware builds are not a production release until the firmware qualification plan in [the design review](uni-v2-design-review-2026-09-22.md) section 9 is executed and a manifest is signed off with hardware revision, module lot/revision, test matrix, results, toolchain/QMK commit, and approver. Blank or unperformed tests are not passes.

## Assembly and hole qualification

1. Order a small prototype using the current `jlcpcb/prototype` package. Check CAM shows 28 circular 2.06 mm plated shared switch holes (2.84 mm land, ~0.39 mm annulus), 56 routed non-plated NPTH locator slots (~1.75 x 2.17 mm), no plated slots, and 6 plated 2.2 mm carrier mounting holes. Measure finished holes on a sample.
2. For each exact switch SKU (manufacturer and full part number, not just MX/Alps/Choc family), record the SKU and try a dry fit before soldering. Inspect adjacent hole walls, body seating, plate engagement and full keycap travel. The enlarged shared holes must not permit a skewed switch to disengage from its plate. Passing one SKU does not qualify its family or any other SKU in the same family; a SKU without a passing result for every check in this section is not shippable.
3. Solder samples and inspect barrel wetting/fill and retention. Perform a pull/retention test and a controlled rework cycle (desolder and reflow one sample) for each SKU; reject inadequate fill, fragile pins, failed retention, or rework damage. Adjust the assembly process or qualify a switch-specific footprint rather than assuming the larger hole is universally suitable. Record the pass/fail result against the exact SKU.
4. Assemble only the new matching plate set. Confirm thumb mounting holes at y=116 mm and flip the backplate. Use M2 hardware within the documented 3.8 mm diameter envelope; verify actual screw lengths do not bottom out, clamp conductors or intrude into keycap travel. Do not countersink plated PCB holes.
5. Verify the actual 2.54 mm module spacing, 12 mm backplate spacing, solder-tail clearance and cable overmold. Keep BOOT and the removable backplate accessible. Check exposed conductors cannot touch the enclosure, desk hardware or loose fasteners; leave the KB2040 power-protection bypass open.

## Probe access for this prototype

The primary probe and pogo-fixture interface for this revision is the set of 17 labelled flat SMD test pads on the carrier's `B.Cu` side (`TP1`-`TP17`), silkscreened `GND`, `3V3`, `RST`, `R0`-`R2`, and `C0`-`C10`, plus three `B.Cu` fiducials (`FID1`-`FID3`) for pogo-fixture and vision alignment. The pads are 1.5 x 2.5 mm ENIG lands on a 2.54 mm pitch in one row below the module, clear of the module body, so they are reachable with the module, switches and switch plate fitted once the backplate is removed. Probe by silkscreen label, not by inferred position or hand measurement. The pogo-fixture map, `jlcpcb/prototype/test-fixture-map.csv`, is generated from the board by `scripts/export_fabrication.py` and lists each pad's reference, net, label, centre and size in the position file's axes (bottom side; Y negated); pogo-pin selection is left to the fixture design.

### U1-pad fallback (when flat test pads are unavailable or unpopulated)

Probe the existing plated U1 header pads from the carrier front, using insulated fine probes. Establish orientation against the schematic and PCB pad number before probing; do not rely on a mirrored back-side view. Confirm access before installing switch plates. These are existing solder/header contacts, not dedicated flat pogo lands; fixture contact geometry must account for fitted pins and solder.

| Signal | Carrier contact |
| --- | --- |
| GND | U1 pads 3, 4 or 23; grounded mounting pads H1–H6 |
| +3V3 | U1 pad 21 |
| Reset | U1 pad 22 / SW1 pad 1 |
| row0 / row1 / row2 | U1 pads 20 / 14 / 13 |
| col0 / col1 / col2 / col3 / col4 | U1 pads 19 / 18 / 17 / 16 / 15 |
| col5 / col6 / col7 / col8 / col9 / col10 | U1 pads 12 / 11 / 10 / 9 / 8 / 7 |
| Individual switch-to-diode junction | D1–D28 pad 2 (anode); cathode pad 1 is the row |

Use the diagnostic UF2 and `qmk console` to locate a key with repeated raw transitions while untouched or mechanically held. Each record names its matrix row/column and cumulative edge count, alongside raw/debounced state. Console logging changes timing; measure scan settling/diode low-level margin with an oscilloscope at the row/column test pads (or the U1 fallback contacts) and the normal steno firmware.

## Firmware interruption and chord checks

- Test every key, all four stars, both S keys, both number keys, rolled chords and staggered releases in QWERTY, then Gemini PR and Plover HID. Verify actual paper-tape output.
- Hold a clean key while a second switch chatters; the clean key must report independently. Verify clean short presses and releases near the 5 ms boundary. Choose the final debounce interval from measured switch behavior.
- With HID, press a key, interrupt transport before release, release, then restore USB/Plover. Verify no permanently held key remains. Repeat with keys held across sleep/wake, hub/bus reset and cable reconnect; power-loss and resume are different cases.
- Briefly stall the HID reader during a complete chord, resume it, and check press/release order. Also stress beyond the bounded queue: exact stroke preservation is not expected across a long stall, but final all-up must recover. Correct any interrupted/incomplete output before resuming transcription.
- Restart Plover without power-cycling the board and test both protocols. Verify a stuck switch can be identified in diagnostic telemetry. Gemini PR deliberately waits for all steno keys to release; do not add a timeout that silently truncates held strokes.
- Exercise reset double-tap and physical BOOT recovery. Perform enclosure ESD/accidental-contact testing with appropriate lab equipment at the level, discharge points and pass criteria in the [grounding and ESD policy](uni-v2-electromechanical-bom-and-stackup.md#grounding-and-esd-policy-f-07); CAD/ERC/DRC cannot establish immunity.

## End-of-line production test

Minimum end-of-line fixture checklist for this revision, from the design review section 9.5. Every item is mandatory before a unit passes production test; record pass/fail and the exact fixture reading for each. A unit failing any item is not shippable; record the failure and disposition before rework or scrap.

- [ ] Verify no +3V3-to-GND short before power (see the unpowered resistance check above).
- [ ] Current-limit first power and record idle current for this unit.
- [ ] Identify firmware version/hash and hardware revision (cite the firmware build hash from `Firmware/kb2040/builds/manifest.json` for rev A or `Firmware/rp2040/builds/manifest.json` for rev B).
- [ ] Test reset and bootloader entry.
- [ ] Exercise every row/column and every switch position.
- [ ] Detect opens, shorts, reversed diodes, and impossible simultaneous activations.
- [ ] Exercise each shipped firmware protocol/personality.
- [ ] Verify USB disconnect/reconnect releases all keys.
- [ ] Record serial/lot, module lot/revision, and pass/fail details.
