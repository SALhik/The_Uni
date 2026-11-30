// SPDX-License-Identifier: GPL-2.0-or-later
// Bench-only raw-matrix telemetry, alongside the existing QWERTY keymap.
#include "../qwerty/keymap.c"
#include "print.h"
#include "usb_main.h"

extern matrix_row_t raw_matrix[MATRIX_ROWS];
static matrix_row_t previous[MATRIX_ROWS];
static uint32_t edges[MATRIX_ROWS][MATRIX_COLS];
static uint32_t reported[MATRIX_ROWS][MATRIX_COLS];

void matrix_scan_user(void) {
    for (uint8_t row = 0; row < MATRIX_ROWS; ++row) {
        matrix_row_t changed = raw_matrix[row] ^ previous[row];
        for (uint8_t col = 0; col < MATRIX_COLS; ++col) {
            if (changed & ((matrix_row_t)1 << col)) ++edges[row][col];
        }
        previous[row] = raw_matrix[row];
    }
}

void housekeeping_task_user(void) {
    static uint32_t last;
    static uint16_t reported_drops;
    if (timer_elapsed32(last) < 250) return;
    last = timer_read32();
    // Provided by the pinned QMK patch; counts USB events lost to a full queue.
    uint16_t drops = usb_event_queue_dropped_count();
    if (drops != reported_drops) {
        reported_drops = drops;
        uprintf("%lu usb_event_drops=%u\n", (unsigned long)last, (unsigned)drops);
    }
    for (uint8_t row = 0; row < MATRIX_ROWS; ++row) {
        for (uint8_t col = 0; col < MATRIX_COLS; ++col) {
            if (edges[row][col] == reported[row][col]) continue;
            reported[row][col] = edges[row][col];
            uprintf("%lu r%u c%u raw=%u cooked=%u edges=%lu\n",
                    (unsigned long)last, row, col,
                    (unsigned)((raw_matrix[row] >> col) & 1),
                    (unsigned)((matrix_get_row(row) >> col) & 1),
                    (unsigned long)edges[row][col]);
        }
    }
}
