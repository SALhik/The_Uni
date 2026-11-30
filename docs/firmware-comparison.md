# Firmware comparison: earlier KB2040 build and Uni v4

Use the adapted Uni v4 QMK source as the maintained base for this PCB. It improves traceability to upstream and adds an optional Plover HID build. The comparison found no evidence that the previous Gemini PR build had inferior scanning or chord handling: both use standard QMK code and identical key assignments. Stability on this particular hardware still requires an assembled-board test.

## What was compared

The earlier `Firmware/kb2040/uni_kb2040` definition was compared against `keyboards/stenokeyboards/the_uni/rp_2040` and its inherited Uni keymaps at QMK commit `08c662f286ddfd12a985f57b584b02eca5af0ae6`. This is the same QMK revision used for our earlier builds, allowing a source comparison without conflating changes in QMK itself.

The manufacturer's [download repository](https://github.com/petercpark/stenokeyboards-firmware) was inspected at `5c48c493819b1e41ce7ceae1519e6b4e8be105c9`. It supplies v4 default, QWERTY, utility-belt and HID binaries and directs source builds to QMK. Those distributed binaries do not establish which exact QMK revision and build settings produced them. This report compares the identified upstream source, not a reconstructed or hardware-tested equivalent of every manufacturer's binary.

## Findings and decision

| Area | Earlier KB2040 build | Upstream v4 source / official offerings | Updated KB2040 build |
| --- | --- | --- | --- |
| MCU and engine | RP2040, standard QMK | RP2040, standard QMK | Pinned QMK plus reviewed ChibiOS HID queue patch |
| 28-key steno assignments | Original Uni layout | Identical assignments | Official assignments retained |
| QWERTY assignments | 28 distinct keys | Identical assignments | Official keymap source copied unchanged |
| Matrix and diodes | 3 × 11, 28 populated positions, COL2ROW | Identical logical layout and direction | Retained; checked against this PCB |
| Physical GPIO wiring | Matches KB2040 PCB | Different GPIO wiring | Keeps the verified KB2040 mapping |
| Debounce | Explicit 5 ms, standard `sym_defer_g` | QMK defaults: 5 ms, `sym_defer_g` | Explicit 5 ms `sym_defer_pk`; noisy keys isolated |
| NKRO default | Legacy C configuration macro | `host.default.nkro` configuration | Uses upstream data configuration |
| Recovery | Bootmagic and 500 ms double-tap reset | Same features | Upstream `config.h` copied unchanged |
| Gemini PR | Only Gemini PR compiled | Both serial protocols enabled by QMK default; keymap selects Gemini at startup | Only Gemini PR compiled; removes the redundant runtime selection callback |
| Plover HID | Not supplied | Available as an official v4 download | Separate build with delivery-aware queueing/session resync and the same assignments |
| Extra/media key support | Disabled | Enabled | Enabled to match upstream; no keys reassigned |
| QWERTY USB interfaces | Steno disabled | Board-wide steno setting is inherited | Steno disabled for the dedicated diagnostic build |
| Utility belt / embedded translation | Not supplied | Separate offerings | Not included in these four builds |

Matching v4's physical pins would require a hardware change because the KB2040 does not expose all of them. There is no need to change the PCB to use its logical layout or the QMK engine. The adapted firmware keeps the existing independent board identity and USB VID/PID, with device version `3.0.0` for the rev B on-board RP2040 carrier (rev A, the KB2040 module, used `2.1.0`). It uses generic RP2040 support with native GPIO names, the default Winbond W25Q stage-2 boot loader, and board overrides the generic board omits (64x crystal start-up, 16 MiB flash); see [the firmware README](../Firmware/rp2040/README.md#board-configuration-rev-b-on-board-rp2040).

The v4's runtime `steno_set_mode()` call assumes multiple serial protocols are compiled. Our Gemini-only build has no protocol to switch, so it omits that callback and uses QMK's Gemini default. The HID build also omits it and explicitly disables `STENO_ENABLE`: QMK makes serial steno and Plover HID mutually exclusive. The HID build now applies the [reviewed QMK patch](../Firmware/patches/README.md); Gemini PR's protocol implementation is unchanged.

## Which one is better?

The adapted v4 source is the better maintenance base because its provenance and intentional differences are recorded and checked. Plover HID is the more convenient connection option for a current Plover installation; QMK documents built-in support starting at Plover 5.1.0. Gemini PR remains useful for existing setups and older installations. No measured reliability or latency improvement is claimed over the earlier firmware.

Start physical testing with the QWERTY build, then use HID or Gemini PR according to the Plover setup. Test individual keys, overlapping chords, both number keys, all four asterisk keys, USB reconnect and reset recovery. Plover HID reports held keys whereas Gemini PR sends completed strokes, so verify stroke grouping and releases in Plover's paper tape for each protocol.

## Verification and provenance

- [Source comparison](../reports/firmware-comparison/source-comparison.json) records equality of all 28 steno and QWERTY assignments, logical layout and diode direction before modification.
- [Previous build manifest](../reports/firmware-comparison/previous-build-manifest.json) preserves the earlier source/binary fingerprints.
- [Upstream provenance](../Firmware/upstream.json) pins the official QMK sources and their hashes.
- [Current (rev B) build manifest](../Firmware/rp2040/builds/manifest.json) and the [rev A manifest](../Firmware/kb2040/builds/manifest.json) record all four clean builds each, dependency revisions, source/binary fingerprints and protocol-symbol checks.
- [Fresh design check](../reports/firmware-comparison/design-check/connectivity.json) verifies the firmware's GPIO and matrix mapping against the schematic/PCB audit.
- `scripts/build_firmware.py` verifies key assignments and upstream configuration, selected protocol code in each ELF, all UF2 block headers, RP2040 family ID and flash address bounds. Host fault tests exercise debounce and HID queue behavior. These checks do not exercise live USB, electrical timing or physical switches.

References: [upstream Uni v4 definition](https://github.com/qmk/qmk_firmware/tree/08c662f286ddfd12a985f57b584b02eca5af0ae6/keyboards/stenokeyboards/the_uni), [manufacturer firmware guidance](https://docs.stenokeyboards.com/customize/firmware), [QMK steno/HID documentation](https://docs.qmk.fm/features/stenography), [KB2040 pinout](https://learn.adafruit.com/adafruit-kb2040/pinouts).
