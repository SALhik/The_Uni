# RP2040 firmware (rev B, on-board RP2040)

This folder is for the rev B carrier with the RP2040 on the PCB. If you have a rev A carrier with an Adafruit KB2040 module, use [../kb2040/](../kb2040/README.md) instead.

Use `uni_kb2040/`, an adaptation of the upstream Uni v4 QMK definition for this PCB. The v4 key assignments and recovery settings are retained with this board's RP2040 GPIO mapping, per-key debounce, and a pinned QMK HID reliability patch. See the [comparison and rationale](../../docs/firmware-comparison.md) and [pinned upstream sources](../upstream.json). These are independent builds, not official StenoKeyboards releases.

- [Plover HID firmware](builds/uni_kb2040_hid.uf2): recommended for Plover **5.1.0 or newer** with built-in HID support. Select **Plover HID** as the machine; no serial-port selection is needed. It uses the v4's 28-key steno layout with [delivery-aware queueing and session resynchronization](../patches/README.md).
- [Gemini PR firmware](builds/uni_kb2040_default.uf2): retains the existing serial workflow and supports older Plover installations. Select **Gemini PR** and the keyboard's serial port.
- [QWERTY test firmware](builds/uni_kb2040_qwerty.uf2): the official Uni QWERTY keymap, with all 28 switches producing distinct ordinary keys and NKRO enabled by default. Useful for testing individual keys and chords.

- [Raw matrix diagnostic firmware](builds/uni_kb2040_diagnostic.uf2): QWERTY plus console telemetry. Run `qmk console`; each changed key reports row/column, raw and debounced state, and cumulative raw transition count, at most once per 250 ms. Use this to locate chatter or stuck keys. Console traffic affects scan timing; use an oscilloscope for electrical timing measurements.

The UF2 files in `builds/` are built for rev B (`device_version` 3.0.0, 16 MiB flash, settings at `0x10FFE000`; the manifest records `"hardware_revision": "B"`). Do not flash them to a rev A KB2040 carrier; the rev A (2.1.0) builds are in [../kb2040/builds/](../kb2040/builds/). These are compiled prototype builds, **not physically tested firmware and not a production release** (`hardware_tested: false`; the sign-off required to change that is in [release control](../../docs/uni-v2-release-control.md)). [manifest.json](builds/manifest.json) records the QMK commit, dependency revisions, compiler, source hashes, binary hashes, protocol checks and the board constants read back from each image. The old AVR source and HEX in `../legacy-avr/` are retained only as historical files; do not flash that HEX to a KB2040. Likewise, the official v4 UF2 downloads use different GPIO pins and cannot be flashed unchanged to this PCB.

## Board configuration (rev B, on-board RP2040)

QMK has no matching board, so the definition uses the generic RP2040 ChibiOS board, whose Pico SDK binding describes a Raspberry Pi Pico: 2 MiB flash and a 1x crystal-startup delay. `config.h` overrides that for this carrier: `PICO_FLASH_SIZE_BYTES` 16 MiB (W25Q128JVSIQ), `PICO_XOSC_STARTUP_DELAY_MULTIPLIER 64` (kept from rev A as a safe margin for the ABM8-272-T3 crystal) and no RP2040 B0 support, and `rules.mk` links the 16 MiB flash region. `uni_kb2040.c` makes the build fail unless the compiled crystal start-up delay is 3008 cycles and wear-levelling storage starts at `0x10FFE000`, and publishes those constants and the `UNIB` identity word in the image. The default W25Q stage-2 boot loader supports the W25Q128JV unchanged. The directory and target keep the historical name `uni_kb2040`.

Rev A (KB2040 module) used the same multiplier, 8 MiB flash and storage at `0x107FE000`; that firmware is kept in [../kb2040/](../kb2040/README.md) and described in the [firmware comparison](../../docs/firmware-comparison.md).

**Settings migration:** storage moved again for rev B, so the first boot of a rev B build starts from default settings. Re-select any saved preference once.

## Flash and recover

Hold the on-board BOOT switch (SW2) while plugging in USB, or hold BOOT and press RESET (SW1), then copy the chosen UF2 onto `RPI-RP2`. The board reconnects automatically. After this firmware is installed, pressing RESET twice within 500 ms also enters the bootloader; a test fixture can do the same by pulsing the `RST` test pad (TP5) to `GND` twice. Holding the top-left key while connecting USB invokes QMK Bootmagic. BOOT remains the recovery path if the firmware cannot start; check whether the back plate covers SW2 (see [Case/README.md](../../Case/README.md)). SWD is exposed on test pads TP6 (SWCLK) and TP7 (SWDIO) for a debug probe.

## Matrix mapping

| Signal | RP2040 QFN pin | RP2040 GPIO |
| --- | --- | --- |
| row0 | 41 | GP29 |
| row1 | 30 | GP19 |
| row2 | 13 | GP10 |
| col0 | 40 | GP28 |
| col1 | 39 | GP27 |
| col2 | 38 | GP26 |
| col3 | 29 | GP18 |
| col4 | 31 | GP20 |
| col5 | 12 | GP9 |
| col6 | 11 | GP8 |
| col7 | 9 | GP7 |
| col8 | 8 | GP6 |
| col9 | 7 | GP5 |
| col10 | 6 | GP4 |

The definition uses native GPIO names, `COL2ROW`, 5 ms symmetric per-key debounce (`sym_defer_pk`), the RP2040 bootloader and QMK's generic RP2040 board support with the overrides above and the default Winbond-compatible second-stage bootloader. The GPIO assignment is unchanged from rev A, so `matrix_pins` did not change. Rows 0/1 use all eleven columns; row 2 uses columns 2-7. `scripts/check_design.py` compares this mapping and layout to the PCB audit.

## Rebuild

Install QMK's build prerequisites and an ARM embedded toolchain with newlib. These binaries were built with Arm GNU 14.3.Rel1 (`arm-gnu-toolchain-14.3.rel1`) and QMK commit `261e936c14c7b732a2fd6c9bd2a5ac4f405a987f`; Homebrew's bare `arm-none-eabi-gcc` lacks the C library headers and cannot build QMK.

In a separate QMK checkout at that commit:

```sh
git submodule update --init --recursive
```

With `qmk` and the ARM toolchain on your PATH, run from this repository:

```sh
python3 scripts/check_design.py
python3 scripts/build_firmware.py --qmk-dir /path/to/qmk_firmware
```

The build script verifies the pinned upstream sources and key assignments, checks that `config.h` is the upstream recovery configuration plus exactly the rev B board overrides with their expected values, copies the definition into the checkout's dedicated `keyboards/uni_kb2040/` directory (replacing its previous contents), temporarily applies the pinned patch and runs fault-injection tests, and clean-builds all four variants. For each image it checks the protocol symbols and every UF2 block, requires the ELF's linked flash region to end at `0x11000000`, reads the board identity words back out of the published UF2 (16 MiB flash, EEPROM base `0x10FFE000`, crystal multiplier 64, start-up delay 3008), and requires the first 256 bytes to equal the pinned W25Q stage-2 loader. Only then does it update the builds and manifest. It restores the upstream patched files on completion or failure and refuses a dirty checkout or a tracked QMK keyboard. The patch is required: copying only the keyboard directory does not include the HID fix. Build logs are in `reports/firmware-comparison/`.

The pin moved from `08c662f2` to `261e936c` to pick up QMK PR #26570 (`ec8a1b654`, "Fix ChibiOS control OUT buffer sizing"). The RP2040 USB driver copies a whole control packet into the EP0 OUT buffer, and the older `usb_main.c` handed it a 2-byte buffer for HID `SET_REPORT` (keyboard LEDs) and a 7-byte one for CDC `SET_LINE_CODING` (the Gemini PR serial port), so a longer packet overran adjacent `.bss`. The upstream Uni sources, the four ChibiOS/Pico SDK submodule revisions and the HID patch are unchanged by the move. The rev A firmware in `../kb2040/` was rebuilt on the same commit. Plover 5.4.2 itself needed no firmware change: its release notes contain no HID protocol changes.

The HID queue preserves 64 pending transitions across short backpressure. Overflow and USB session changes discard stale pending history and synchronize current state. A session event dropped because the 16-entry USB event queue was full still forces one resynchronization through an interrupt-safe latch, and dropped events are counted. This prevents a forgotten final release but cannot preserve every stroke through a long stall/disconnect; inspect Plover output after recovery. See the [queue policy](../patches/README.md).

No `CONVERT_TO` option is needed for this native definition. Preserve the original GPL notices when redistributing firmware. QMK and its dependencies retain their upstream licenses; source for the bundled QMK build is available at the pinned [QMK revision](https://github.com/qmk/qmk_firmware/tree/261e936c14c7b732a2fd6c9bd2a5ac4f405a987f).

Before relying on the keyboard, test all 28 individual keys with the QWERTY build, simultaneous chords, release/debounce behavior, Plover HID and Gemini PR output in Plover, USB reconnect and both bootloader recovery methods. After replacing an earlier build, use Bootmagic once if you need to clear saved settings and restore the defaults.

References: [QMK RP2040 support](https://docs.qmk.fm/platformdev_rp2040), [stenography and HID requirements](https://docs.qmk.fm/features/stenography), [StenoKeyboards firmware](https://docs.stenokeyboards.com/customize/firmware), [RP2040 hardware design guide](https://datasheets.raspberrypi.com/rp2040/hardware-design-with-rp2040.pdf).
