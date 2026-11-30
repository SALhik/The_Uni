# Firmware

Two independent firmware sets, one per hardware revision. Pick the folder that matches the board in front of you. Images from one set must not be flashed to the other revision.

| Folder | Hardware | `device_version` | Flash / settings base | Status |
| --- | --- | --- | --- | --- |
| [kb2040/](kb2040/README.md) | Rev A: Adafruit KB2040 module on the carrier | 2.1.0 | 8 MiB, `0x107FE000` | Frozen snapshot restored from `2f6d630`; not rebuilt by the current scripts |
| [rp2040/](rp2040/README.md) | Rev B: on-board RP2040 and 16 MiB W25Q128JV | 3.0.0 | 16 MiB, `0x10FFE000` | Current; rebuilt by `scripts/build_firmware.py` |

Both are compiled prototype builds that have **not been tested on hardware** (`hardware_tested: false`).

Shared between them: [patches/](patches/README.md) (the QMK Plover HID reliability patch), [upstream.json](upstream.json) (pinned upstream QMK sources) and [legacy-avr/](legacy-avr/) (historical AVR files; do not flash to either board).

## Flashing a KB2040 (rev A)

1. Choose a UF2 from [kb2040/builds/](kb2040/builds/): `uni_kb2040_qwerty.uf2` first to test every key, then `uni_kb2040_hid.uf2` (Plover 5.1.0+, machine **Plover HID**) or `uni_kb2040_default.uf2` (machine **Gemini PR**, pick the serial port).
2. Hold the KB2040's BOOT button while plugging in USB, or hold BOOT and tap RESET on a powered board.
3. Copy the `.uf2` onto the `RPI-RP2` drive that appears. It unmounts and the keyboard restarts by itself.

If the keyboard misbehaves, repeat step 2 to get back into the bootloader; BOOT works even when the firmware is broken. Full details and recovery options are in the [kb2040 README](kb2040/README.md#flash-and-recover).

## Flashing the rev B board

See [rp2040/README.md](rp2040/README.md#flash-and-recover): the on-board BOOT switch (SW2) plays the same role.
