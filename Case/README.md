# Plates and enclosure

All seven mechanical KiCad boards pass KiCad **10.0.6** DRC with zero errors or warnings. The main PCB brings the repository total to eight checked boards. Reports are in [reports/fixes](../reports/fixes/).

The MX/Choc and Alps plates now contain mechanical features only: obsolete copper pads/fills were removed, and all six mounting holes per plate are now 2.2 mm unplated holes for M2 hardware. Board profiles and switch openings were preserved. Embedded features are deliberately self-contained instead of pointing to electrical footprint libraries that would restore the removed copper. On the back plate, three artwork polygons crossing the board edge were moved to the fabrication layer; they remain editable but do not print on the silkscreen. The Alps plate's mounting-hole footprints previously kept the identity/description/value text of their original `4.3 mm, M4, DIN965` library part even after the drill was changed to 2.2 mm M2; that text now reads `2.2 mm, M2, DIN965` to match the drill and the other plates. `scripts/check_manufacturing.py` rejects any `Case/**/*.kicad_pcb` mounting-hole footprint whose identity/description text and actual drill diameter disagree.

Fresh Gerbers, drills and DXFs are in [jlcpcb/prototype](../jlcpcb/prototype/). Use the `mx-choc-plate`, `alps-plate` or `back-plate` package as appropriate. These are mechanical plates with no electrical copper. Their mounting holes are specified in the NPTH drill files. The old DXF, STL, FreeCAD and `backplate/Gerbers` files are historical outputs, not regenerated enclosure releases.

## Mounting revision and hardware envelope

The two thumb-area mounting holes moved from y = 127 to y = 116 mm. Carrier centers are (84.93125, 116) and (199.23125, 116). Both switch plates and the KiCad case outlines match; the backplate has the mirrored pattern and must be flipped. **Do not mix this carrier with older plates, DXFs, or printed enclosures.** The export check verifies all six centers and diameters, including the backplate transform.

Use M2 fasteners and round spacers with a maximum 3.8 mm bearing/body diameter at the carrier and switch plate; larger screw heads, washers, or hex spacers need a separate clearance check. Do not countersink the plated carrier holes. The switch courtyard bounds a maximum 15.6 × 15.6 mm switch housing with 0.2 mm assembly allowance per side; oversized housings need a new footprint/clearance review. This is a component-body envelope, not the keycap or finger-access envelope. Thumb-area holes were moved to avoid housing interference. Verify keycap travel and fastener height in the actual stack.

## Bottom-side component allowance (rev B)

Rev B has no plug-in module: the RP2040 circuit, USB-C receptacle (J1) and RESET/BOOT switches are SMT parts soldered directly to the carrier's bottom face. There are no headers, sockets or insulating spacer to fit. The tallest bottom-side parts are J1 and the two tact switches; from their manufacturer drawings they are expected to be a few millimetres tall, well below the 7.31 mm the KB2040 module occupied, but this has not been measured on a built board.

| Dimension | Design allowance |
| --- | --- |
| Carrier bottom to back-plate top | 12 mm M2 standoffs (unchanged from rev A) |
| USB-C receptacle | J1 on the carrier bottom at the top board edge, so the cable now enters several millimetres closer to the carrier than rev A's module-mounted receptacle, which sat below the header spacer and module |
| USB plug overmold | At most 8 mm tall, centered on J1; open sides |

Before ordering plates or an enclosure for rev B, re-check:

- **Back-plate cutout.** SW2 (BOOT) sits at the top edge, and some controller parts lie outside the former KB2040 cutout. With 12 mm standoffs nothing touches the back plate, but BOOT is only reachable with the back plate removed unless a cutout is added over SW2.
- **Cable opening.** The plug's centre line moved from below the module to just below the carrier, so any enclosure or plate opening sized for rev A must be moved to match J1.
- **Plug overmold vs. switch plate.** A centred 8 mm overmold extends a little above the carrier's top surface outside the board edge. Confirm the switch plate outline does not overhang J1.

These dimensions define an assembly target, not a verified fit of a purchased cable. Firmware double-tap reset (SW1 twice within 500 ms) enters the bootloader once firmware is running; SW2 held at power-up is the recovery path. Use a switch-appropriate upper plate and spacer height: MX, Alps and Choc do not share a universal plate-to-PCB stack height.

The existing full 3D-printed enclosure is **not qualified for this stack**. Its different STL variants and the moved USB-C position prevent a reliable fit claim. Its KiCad outline files pass DRC, but that does not check a solid model or its vertical clearance.

Rev A's KB2040 allowance (module height, 2.54 mm header spacing) is recorded in [mechanical-allowance.json](../reports/fixes/mechanical-allowance.json) as history; it does not apply to rev B.
