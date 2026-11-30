# KB2040 firmware (rev A, Adafruit KB2040 module)

**Frozen snapshot of rev A (`device_version` 2.1.0), restored unchanged from commit `2f6d630`.** The sources, UF2 files and `builds/manifest.json` here are byte-identical to that commit. Use this folder when the carrier takes an Adafruit KB2040 module. For the rev B carrier with the RP2040 on the PCB, use [../rp2040/](../rp2040/README.md); do not flash those images to a KB2040.

Use `uni_kb2040/`, an adaptation of the upstream Uni v4 QMK definition for this PCB. The v4 key assignments and recovery settings are retained with this board's KB2040 GPIO mapping, per-key debounce, and a pinned QMK HID reliability patch. See the [comparison and rationale](../../docs/firmware-comparison.md) and [pinned upstream sources](../upstream.json). These are independent builds, not official StenoKeyboards releases.

- [Plover HID firmware](builds/uni_kb2040_hid.uf2): recommended for Plover **5.1.0 or newer** with built-in HID support. Select **Plover HID** as the machine; no serial-port selection is needed. It uses the v4's 28-key steno layout with [delivery-aware queueing and session resynchronization](../patches/README.md).
- [Gemini PR firmware](builds/uni_kb2040_default.uf2): retains the existing serial workflow and supports older Plover installations. Select **Gemini PR** and the keyboard's serial port.
- [QWERTY test firmware](builds/uni_kb2040_qwerty.uf2): the official Uni QWERTY keymap, with all 28 switches producing distinct ordinary keys and NKRO enabled by default. Useful for testing individual keys and chords.

- [Raw matrix diagnostic firmware](builds/uni_kb2040_diagnostic.uf2): QWERTY plus console telemetry. Run `qmk console`; each changed key reports row/column, raw and debounced state, and cumulative raw transition count, at most once per 250 ms. Use this to locate chatter or stuck keys. Console traffic affects scan timing; use an oscilloscope for electrical timing measurements.

These are compiled prototype builds, **not physically tested firmware and not a production release** (`hardware_tested: false`; the sign-off required to change that is in [release control](../../docs/uni-v2-release-control.md)). [manifest.json](builds/manifest.json) records the QMK commit, dependency revisions, compiler, source hashes, binary hashes, protocol checks and the board constants read back from each image. The old AVR source and `the_uni_qwerty.hex` are retained only as historical files in [../legacy-avr/](../legacy-avr/); do not flash that HEX to a KB2040. Likewise, the official v4 UF2 downloads use different GPIO pins and cannot be flashed unchanged to this PCB.

## KB2040 board configuration (device version 2.1.0)

QMK has no KB2040 board, so the definition uses the generic RP2040 ChibiOS board, whose Pico SDK binding describes a Raspberry Pi Pico: 2 MiB flash and a 1x crystal-startup delay. Builds up to 2.0.2 inherited that model. Some KB2040 samples need the longer crystal start-up the official Adafruit SDK header specifies, so those builds could fail cold starts or USB enumeration intermittently, and they stored settings at `0x101FE000` instead of the end of the module's 8 MiB flash.

From 2.1.0, `config.h` supplies the official KB2040 values (`PICO_XOSC_STARTUP_DELAY_MULTIPLIER 64`, 8 MiB flash, no RP2040 B0) and `rules.mk` links the 8 MiB flash region. `uni_kb2040.c` makes the build fail unless the compiled crystal start-up delay is 3008 cycles and wear-levelling storage starts at `0x107FE000`, and publishes those constants in the image. Stage-2 boot (W25Q) and the flash clock divider are identical on both boards and unchanged.

**Settings migration:** storage moved, so the first boot of 2.1.0 after any 2.0.x build starts from default settings; nothing is migrated because 2.0.x was never hardware-released. Re-select any saved preference once. Downgrading to 2.0.x likewise reads its old location.

## Flash and recover

1. Pick an image from `builds/`. For a first flash use `uni_kb2040_qwerty.uf2` to check all 28 switches, then `uni_kb2040_hid.uf2` (Plover 5.1.0 or newer) or `uni_kb2040_default.uf2` (Gemini PR).
2. Hold the KB2040's BOOT button while plugging in USB. Alternatively, with the board already powered, hold BOOT and press RESET once, then release both.
3. A drive named `RPI-RP2` mounts. Copy the chosen `.uf2` onto it (Finder or `cp`). The drive disappears and the board reconnects on its own; that is normal.
4. Optionally compare the file's SHA-256 with `builds/manifest.json` first (`shasum -a 256 <file>`).

The board reconnects automatically. After this firmware is installed, pressing the external reset switch twice within 500 ms also enters the bootloader; a test fixture can do the same by pulsing the `RST` test pad to `GND` twice. Holding the top-left key while connecting USB invokes QMK Bootmagic. Physical BOOT access remains the recovery path if the firmware cannot start: the module's components, including BOOT, face the backplate, so removing the six-screw backplate exposes BOOT without disturbing the plate, switches or module. The carrier does not expose SWD.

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

The definition uses native GPIO names, `COL2ROW`, 5 ms symmetric per-key debounce (`sym_defer_pk`), the RP2040 bootloader and QMK's generic RP2040 board support with the KB2040 overrides above and the default Winbond-compatible second-stage bootloader. The KB2040's unused NeoPixel and QT connector are not configured. Rows 0/1 use all eleven columns; row 2 uses columns 2-7. `scripts/check_design.py` compares the identical mapping and layout in `../rp2040/uni_kb2040/keyboard.json` to the PCB audit.

## Rebuild

`scripts/build_firmware.py` now builds only the rev B firmware in `../rp2040/`. To reproduce this rev A snapshot, check out commit `2f6d630` in a separate worktree (`git worktree add ../uni-rev-a 2f6d630`) and run the commands below there; its script and layout are the ones that produced these images. The rest of this section describes that commit.

Install QMK's build prerequisites and an ARM embedded toolchain with newlib. These binaries were built with Arm GNU 14.3.Rel1 (`arm-gnu-toolchain-14.3.rel1`) and QMK commit `08c662f286ddfd12a985f57b584b02eca5af0ae6`; Homebrew's bare `arm-none-eabi-gcc` lacks the C library headers and cannot build QMK.

In a separate QMK checkout at that commit:

```sh
git submodule update --init --recursive
```

With `qmk` and the ARM toolchain on your PATH, run from this repository:

```sh
python3 scripts/check_design.py
python3 scripts/build_firmware.py --qmk-dir /path/to/qmk_firmware
```

The build script verifies the pinned upstream sources and key assignments, checks that `config.h` is the upstream recovery configuration plus exactly the KB2040 overrides and that each override equals the pinned SDK's `boards/adafruit_kb2040.h`, copies the definition into the checkout's dedicated `keyboards/uni_kb2040/` directory (replacing its previous contents), temporarily applies the pinned patch and runs fault-injection tests, and clean-builds all four variants. For each image it checks the protocol symbols and every UF2 block, requires the ELF's linked flash region to end at `0x10800000`, reads the board identity words back out of the published UF2 (8 MiB flash, EEPROM base `0x107FE000`, crystal multiplier 64, start-up delay 3008), and requires the first 256 bytes to equal the pinned W25Q stage-2 loader. Only then does it update the builds and manifest. It restores the upstream patched files on completion or failure and refuses a dirty checkout or a tracked QMK keyboard. The patch is required: copying only the keyboard directory does not include the HID fix. Build logs are in `reports/firmware-comparison/`.

The HID queue preserves 64 pending transitions across short backpressure. Overflow and USB session changes discard stale pending history and synchronize current state. A session event dropped because the 16-entry USB event queue was full still forces one resynchronization through an interrupt-safe latch, and dropped events are counted. This prevents a forgotten final release but cannot preserve every stroke through a long stall/disconnect; inspect Plover output after recovery. See the [queue policy](../patches/README.md).

No `CONVERT_TO` option is needed for this native definition. Preserve the original GPL notices when redistributing firmware. QMK and its dependencies retain their upstream licenses; source for the bundled QMK build is available at the pinned [QMK revision](https://github.com/qmk/qmk_firmware/tree/08c662f286ddfd12a985f57b584b02eca5af0ae6).

Before relying on the keyboard, test all 28 individual keys with the QWERTY build, simultaneous chords, release/debounce behavior, Plover HID and Gemini PR output in Plover, USB reconnect and both bootloader recovery methods. After replacing an earlier build, use Bootmagic once if you need to clear saved settings and restore the defaults.

References: [QMK RP2040 support](https://docs.qmk.fm/platformdev_rp2040), [stenography and HID requirements](https://docs.qmk.fm/features/stenography), [StenoKeyboards firmware](https://docs.stenokeyboards.com/customize/firmware), [Adafruit KB2040 controls](https://learn.adafruit.com/adafruit-kb2040/pinouts).
