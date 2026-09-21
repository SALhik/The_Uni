# KB2040 firmware

Use `uni_kb2040/`, an adaptation of the upstream Uni v4 QMK definition for this PCB. The v4 key assignments, recovery settings and QMK engine are retained with this board's KB2040 GPIO mapping. See the [comparison and rationale](../docs/firmware-comparison.md) and [pinned upstream sources](upstream.json). These are independent builds, not official StenoKeyboards releases.

- [Plover HID firmware](builds/uni_kb2040_hid.uf2): recommended for Plover **5.1.0 or newer** with built-in HID support. Select **Plover HID** as the machine; no serial-port selection is needed. It uses QMK's standard HID implementation and the v4's 28-key steno layout.
- [Gemini PR firmware](builds/uni_kb2040_default.uf2): retains the existing serial workflow and supports older Plover installations. Select **Gemini PR** and the keyboard's serial port.
- [QWERTY test firmware](builds/uni_kb2040_qwerty.uf2): the official Uni QWERTY keymap, with all 28 switches producing distinct ordinary keys and NKRO enabled by default. Useful for testing individual keys and chords.

These are compiled prototype builds, not physically tested firmware. [manifest.json](builds/manifest.json) records the QMK commit, dependency revisions, compiler, source hashes, binary hashes and protocol checks. The old `the_uni/` source and `the_uni_qwerty.hex` are retained only as historical AVR files; do not flash that HEX to a KB2040. Likewise, the official v4 UF2 downloads use different GPIO pins and cannot be flashed unchanged to this PCB.

## Flash and recover

Hold the module's BOOT button while plugging in USB, then copy the chosen UF2 onto `RPI-RP2`. The board reconnects automatically. After this firmware is installed, pressing the external reset switch twice within 500 ms also enters the bootloader. Holding the top-left key while connecting USB invokes QMK Bootmagic. Physical BOOT access remains the recovery path if the firmware cannot start.

## Matrix mapping

| Signal | Module pad | RP2040 GPIO |
| --- | --- | --- |
| row0 | 20 | GP29 |
| row1 | 14 | GP19 |
| row2 | 13 | GP10 |
| col0 | 19 | GP28 |
| col1 | 18 | GP27 |
| col2 | 17 | GP26 |
| col3 | 16 | GP18 |
| col4 | 15 | GP20 |
| col5 | 12 | GP9 |
| col6 | 11 | GP8 |
| col7 | 10 | GP7 |
| col8 | 9 | GP6 |
| col9 | 8 | GP5 |
| col10 | 7 | GP4 |

The definition uses native GPIO names, `COL2ROW`, 5 ms debounce, the RP2040 bootloader and QMK's generic RP2040 board support with the default Winbond-compatible second-stage bootloader. The KB2040's unused NeoPixel and QT connector are not configured. Rows 0/1 use all eleven columns; row 2 uses columns 2-7. `scripts/check_design.py` compares this mapping and layout to the PCB audit.

## Rebuild

Install QMK's build prerequisites and an ARM embedded toolchain. These binaries were built with Arm GNU 14.3.Rel1 and QMK commit `08c662f286ddfd12a985f57b584b02eca5af0ae6`.

In a separate QMK checkout at that commit:

```sh
git submodule update --init --recursive
```

With `qmk` and the ARM toolchain on your PATH, run from this repository:

```sh
python3 scripts/check_design.py
python3 scripts/build_firmware.py --qmk-dir /path/to/qmk_firmware
```

The build script verifies the pinned upstream sources and key assignments, copies the definition into the checkout's dedicated `keyboards/uni_kb2040/` directory (replacing its previous contents), clean-builds all three variants, checks their selected protocol symbols and every UF2 block, then updates the builds and manifest. It refuses to replace a tracked QMK keyboard. Build logs are in `reports/firmware-comparison/`.

No `CONVERT_TO` option is needed for this native definition. Preserve the original GPL notices when redistributing firmware. QMK and its dependencies retain their upstream licenses; source for the bundled QMK build is available at the pinned [QMK revision](https://github.com/qmk/qmk_firmware/tree/08c662f286ddfd12a985f57b584b02eca5af0ae6).

Before relying on the keyboard, test all 28 individual keys with the QWERTY build, simultaneous chords, release/debounce behavior, Plover HID and Gemini PR output in Plover, USB reconnect and both bootloader recovery methods. After replacing an earlier build, use Bootmagic once if you need to clear saved settings and restore the defaults.

References: [QMK RP2040 support](https://docs.qmk.fm/platformdev_rp2040), [stenography and HID requirements](https://docs.qmk.fm/features/stenography), [StenoKeyboards firmware](https://docs.stenokeyboards.com/customize/firmware), [Adafruit KB2040 controls](https://learn.adafruit.com/adafruit-kb2040/pinouts).
