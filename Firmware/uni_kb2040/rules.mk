# Native RP2040 pins. The RP2040 sits on the carrier itself, so the generic
# RP2040 ChibiOS board is used and the board constants are supplied by config.h.
BOARD = GENERIC_RP_RP2040

# Model the carrier's 16 MiB W25Q128JV instead of the Pico's 2 MiB default; the
# ChibiOS RP2040 script reads FLASH_LEN for the XIP region length.
LDFLAGS += -Wl,--defsym=FLASH_LEN=16777216

# Keep the compiled board-identity words in the image; --gc-sections would
# otherwise drop them because nothing reads them at run time.
LDFLAGS += -Wl,--undefined=uni_board_identity

# A noisy key must not delay unrelated keys.
DEBOUNCE_TYPE = sym_defer_pk
