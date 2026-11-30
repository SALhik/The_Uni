/* Copyright 2019
 *
 * This program is free software: you can redistribute it and/or modify
 * it under the terms of the GNU General Public License as published by
 * the Free Software Foundation, either version 2 of the License, or
 * (at your option) any later version.
 *
 * This program is distributed in the hope that it will be useful,
 * but WITHOUT ANY WARRANTY; without even the implied warranty of
 * MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
 * GNU General Public License for more details.
 *
 * You should have received a copy of the GNU General Public License
 * along with this program.  If not, see <http://www.gnu.org/licenses/>.
 */

#pragma once

// #define DEBUG_MATRIX_SCAN_RATE

#define RP2040_BOOTLOADER_DOUBLE_TAP_RESET
//#define RP2040_BOOTLOADER_DOUBLE_TAP_RESET_LED GP25
#define RP2040_BOOTLOADER_DOUBLE_TAP_RESET_TIMEOUT 500U

/* Adafruit KB2040 board configuration.
 *
 * QMK selects the ChibiOS board GENERIC_RP_RP2040, whose Pico SDK bindings
 * resolve to boards/pico.h: a Raspberry Pi Pico with 2 MiB of flash and no
 * extra crystal-startup allowance. The KB2040 has 8 MiB of flash and, per the
 * official SDK definition, needs the 64x startup delay because some samples
 * stabilise slowly. QMK force-includes this file into every translation unit,
 * including the Pico SDK sources, so these definitions win over the board
 * header's #ifndef defaults.
 *
 * Values mirror lib/pico-sdk/src/boards/include/boards/adafruit_kb2040.h at
 * the pinned submodule; scripts/build_firmware.py re-checks them against that
 * file and against the compiled artifacts. Stage-2 boot (W25Q080) and the
 * flash clock divider are identical on both boards and stay at the default.
 */
#define PICO_XOSC_STARTUP_DELAY_MULTIPLIER 64
#define PICO_FLASH_SIZE_BYTES (8 * 1024 * 1024)
#define PICO_RP2040_B0_SUPPORTED 0
