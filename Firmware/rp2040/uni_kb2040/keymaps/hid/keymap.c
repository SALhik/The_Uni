/*
Copyright 2021 Peter C. Park <peter@stenokeyboards.com>

This program is free software: you can redistribute it and/or modify
it under the terms of the GNU General Public License as published by
the Free Software Foundation, either version 2 of the License, or
(at your option) any later version.

This program is distributed in the hope that it will be useful,
but WITHOUT ANY WARRANTY; without even the implied warranty of
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
GNU General Public License for more details.

You should have received a copy of the GNU General Public License
along with this program.  If not, see <http://www.gnu.org/licenses/>.
*/

// Adapted from the official Uni keymap: HID uses the same 28 steno keys.
// Gemini initialization is omitted because Plover HID is a separate QMK feature.
#include QMK_KEYBOARD_H

enum uni_layers {
    _PLOVER,
};

const uint16_t PROGMEM keymaps[][MATRIX_ROWS][MATRIX_COLS] = {

    [_PLOVER] = LAYOUT(
        ST_S1,  ST_TL,  ST_PL,  ST_HL,  ST_ST1,  ST_ST3,  ST_FR,  ST_PR,  ST_LR,  ST_TR,  ST_DR ,
        ST_S2,  ST_KL,  ST_WL,  ST_RL,  ST_ST2,  ST_ST4,  ST_RR,  ST_BR,  ST_GR,  ST_SR,  ST_ZR ,
                          ST_N1,  ST_A,   ST_O,    ST_E,    ST_U,   ST_N2),

};
