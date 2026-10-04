# Plates and enclosure

All seven mechanical KiCad boards pass KiCad **10.0.6** DRC with zero errors or warnings. The main PCB brings the repository total to eight checked boards. Reports are in [reports/fixes](../reports/fixes/).

The MX/Choc and Alps plates now contain mechanical features only: obsolete copper pads/fills were removed, and all six mounting holes per plate are now 2.2 mm unplated holes for M2 hardware. Board profiles and switch openings were preserved. Embedded features are deliberately self-contained instead of pointing to electrical footprint libraries that would restore the removed copper. On the back plate, three artwork polygons crossing the board edge were moved to the fabrication layer; they remain editable but do not print on the silkscreen. The Alps plate's mounting-hole footprints previously kept the identity/description/value text of their original `4.3 mm, M4, DIN965` library part even after the drill was changed to 2.2 mm M2; that text now reads `2.2 mm, M2, DIN965` to match the drill and the other plates. `scripts/check_manufacturing.py` rejects any `Case/**/*.kicad_pcb` mounting-hole footprint whose identity/description text and actual drill diameter disagree.

Fresh Gerbers, drills and DXFs are in [jlcpcb/prototype](../jlcpcb/prototype/). Use the `mx-choc-plate`, `alps-plate` or `back-plate` package as appropriate. These are mechanical plates with no electrical copper. Their mounting holes are specified in the NPTH drill files. The old DXF, STL, FreeCAD and `backplate/Gerbers` files are historical outputs, not regenerated enclosure releases.

## Mounting revision and hardware envelope

The two thumb-area mounting holes moved from y = 127 to y = 116 mm. Carrier centers are (84.93125, 116) and (199.23125, 116). Both switch plates and the KiCad case outlines match; the backplate has the mirrored pattern and must be flipped. **Do not mix this carrier with older plates, DXFs, or printed enclosures.** The export check verifies all six centers and diameters, including the backplate transform.

Use M2 fasteners and round spacers with a maximum 3.8 mm bearing/body diameter at the carrier and switch plate; larger screw heads, washers, or hex spacers need a separate clearance check. Do not countersink the plated carrier holes. The switch courtyard bounds a maximum 15.6 × 15.6 mm switch housing with 0.2 mm assembly allowance per side; oversized housings need a new footprint/clearance review. This is a component-body envelope, not the keycap or finger-access envelope. Thumb-area holes were moved to avoid housing interference. Verify keycap travel and fastener height in the actual stack.

## KB2040 mounting allowance

The bottom-mounted module's components face away from the keyboard PCB. Use through-hole headers with an insulating spacer, with header pin 24 (RAW) removed: that carrier position is undrilled so the module can seat only the correct way. Do not solder the castellations flat onto the carrier.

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
