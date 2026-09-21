# Plates and enclosure

All seven mechanical KiCad boards pass KiCad **10.0.6** DRC with zero errors or warnings. The main PCB brings the repository total to eight checked boards. Reports are in [reports/fixes](../reports/fixes/).

The MX/Choc and Alps plates now contain mechanical features only: obsolete copper pads/fills were removed, and mounting holes are unplated at their original drill sizes. Board profiles and switch openings were preserved. Embedded features are deliberately self-contained instead of pointing to electrical footprint libraries that would restore the removed copper. On the back plate, three artwork polygons crossing the board edge were moved to the fabrication layer; they remain editable but do not print on the silkscreen.

Fresh Gerbers, drills and DXFs are in [jlcpcb/prototype](../jlcpcb/prototype/). Use the `mx-choc-plate`, `alps-plate` or `back-plate` package as appropriate. These are mechanical plates with no electrical copper. Their mounting holes are specified in the NPTH drill files. The old DXF, STL, FreeCAD and `backplate/Gerbers` files are historical outputs, not regenerated enclosure releases.

## KB2040 mounting allowance

The bottom-mounted module's components face away from the keyboard PCB. Use through-hole headers with an insulating spacer; do not solder the castellations flat onto the carrier.

Adafruit's official model gives a **33.02 x 17.78 mm board**, **1.57 mm board thickness**, and a **4.77 mm total height** from the module's underside to the top of its USB receptacle. The connector extends approximately 1.153 mm beyond the module's USB edge. Measurements and source hashes are recorded in [mechanical-allowance.json](../reports/fixes/mechanical-allowance.json).

A conservative **open-sided sandwich prototype** can use:

| Dimension | Design allowance |
| --- | --- |
| Carrier bottom to module underside | 2.54 mm insulating header spacing |
| Carrier bottom to back-plate top | 12 mm M2 standoffs |
| Module's furthest component from carrier | 7.31 mm |
| Remaining nominal clearance to back plate | 4.69 mm |
| USB plug overmold | At most 8 mm tall, centered on receptacle; open sides |

These dimensions define an assembly target, not a verified fit of purchased headers or cables. Confirm the actual gap, solder-tail protrusion and cable overmold before soldering. Keep the back plate removable for physical BOOT access; firmware double-tap reset provides normal bootloader access once running. Use a switch-appropriate upper plate and spacer height: MX, Alps and Choc do not share a universal plate-to-PCB stack height.

The existing full 3D-printed enclosure is **not qualified for this stack**. Its different STL variants and unspecified header/cable choices prevent a reliable fit claim. Its KiCad outline files pass DRC, but that does not check a solid model or its vertical clearance. Do not assume the 12 mm sandwich spacing fits those STL files.

Source: [Adafruit's official KB2040 CAD files](https://github.com/adafruit/Adafruit_CAD_Parts/tree/main/5302%20KB2040), [PCB source](https://github.com/adafruit/Adafruit-KB2040-PCB).
