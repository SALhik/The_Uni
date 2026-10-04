# Native RP2040 pins. QMK has no KB2040 board, so the generic RP2040 ChibiOS
# board is used and the Adafruit board constants are supplied by config.h.
BOARD = GENERIC_RP_RP2040

# Model the module's 8 MiB W25Q64 instead of the Pico's 2 MiB default; the
# ChibiOS RP2040 script reads FLASH_LEN for the XIP region length.
LDFLAGS += -Wl,--defsym=FLASH_LEN=8388608

# Keep the compiled board-identity words in the image; --gc-sections would
# otherwise drop them because nothing reads them at run time.
LDFLAGS += -Wl,--undefined=uni_board_identity

# A noisy key must not delay unrelated keys.
DEBOUNCE_TYPE = sym_defer_pk
