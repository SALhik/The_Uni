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

/* Uni rev B on-board RP2040 configuration.
 *
 * The carrier now carries the RP2040, a 16 MiB W25Q128JV QSPI flash and a
 * 12 MHz ABM8-272-T3 crystal directly (the directory and target keep the
 * historical uni_kb2040 name). QMK selects the ChibiOS board
 * GENERIC_RP_RP2040, whose Pico SDK bindings resolve to boards/pico.h: a
 * Raspberry Pi Pico with 2 MiB of flash and no extra crystal-startup
 * allowance. QMK force-includes this file into every translation unit,
 * including the Pico SDK sources, so these definitions win over the board
 * header's #ifndef defaults.
 *
 * The 64x crystal-startup multiplier is the conservative value most
 * third-party RP2040 boards ship with; it only lengthens the worst-case cold
 * start wait. scripts/build_firmware.py re-checks these values against the
 * compiled artifacts. Stage-2 boot (W25Q080) supports the W25Q128JV, and the
 * flash clock divider stays at the default.
 */
#define PICO_XOSC_STARTUP_DELAY_MULTIPLIER 64
#define PICO_FLASH_SIZE_BYTES (16 * 1024 * 1024)
#define PICO_RP2040_B0_SUPPORTED 0
