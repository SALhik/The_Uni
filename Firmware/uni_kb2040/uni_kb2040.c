// Copyright 2026 The Uni contributors
// SPDX-License-Identifier: GPL-2.0-or-later
//
// Board-configuration guard. The carrier has its own RP2040 and 16 MiB
// flash, but QMK builds it with the generic RP2040 ChibiOS board, whose Pico
// SDK bindings describe a Raspberry Pi Pico. If the overrides in config.h stop
// reaching the SDK headers, the firmware silently reverts to a 2 MiB flash
// model and the 1x crystal-startup delay: cold starts become unreliable and
// persistent settings move to the wrong flash offset. Fail the build instead,
// and publish the values that actually got compiled so the release script can
// read them back out of the shipped image.

#include "quantum.h"

#include "hardware/platform_defs.h"
#include "hardware/flash.h"
#include "wear_leveling_rp2040_flash_config.h"

// Same expression as lib/pico-sdk/src/rp2_common/hardware_xosc/xosc.c.
#define UNI_XOSC_STARTUP_DELAY (((XOSC_KHZ + 128) / 256) * PICO_XOSC_STARTUP_DELAY_MULTIPLIER)
#define UNI_EEPROM_BASE (XIP_BASE + (WEAR_LEVELING_RP2040_FLASH_BASE))

_Static_assert(PICO_XOSC_STARTUP_DELAY_MULTIPLIER == 64, "Uni rev B keeps the 64x crystal-startup allowance");
_Static_assert(UNI_XOSC_STARTUP_DELAY == 3008, "Compiled XOSC startup delay must be 3008 cycles");
_Static_assert(PICO_FLASH_SIZE_BYTES == 16u * 1024u * 1024u, "Uni rev B carries 16 MiB of flash");
_Static_assert(PICO_RP2040_B0_SUPPORTED == 0, "RP2040 B0 silicon is not supported");
_Static_assert(UNI_EEPROM_BASE == 0x10FFE000u, "Wear-levelling storage must sit in the last 8 KiB of 16 MiB");

// Nothing references this at run time, so --gc-sections would drop its
// section; `used` does not prevent that (the section is not SHF_GNU_RETAIN).
// rules.mk keeps it with -Wl,--undefined=uni_board_identity, and
// scripts/build_firmware.py locates the symbol in the ELF and reads these
// words back out of the published UF2.
__attribute__((used)) const uint32_t uni_board_identity[] = {
    0x554E4942u, // "UNIB"
    PICO_FLASH_SIZE_BYTES,
    UNI_EEPROM_BASE,
    PICO_XOSC_STARTUP_DELAY_MULTIPLIER,
    UNI_XOSC_STARTUP_DELAY,
};
