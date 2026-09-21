# Fabrication files

Use **[prototype/](prototype/)** for the corrected KB2040 design. Its main board and all plate sources pass KiCad 10.0.6 ERC/DRC as applicable; the main board also passes native schematic parity and the independent connectivity/firmware-map checks.

- `prototype/main-gerbers.zip`: main PCB Gerbers, including solder paste, and separate plated/unplated drills.
- `prototype/POS-unisplit_orthosteno.csv` and `prototype/BOM-unisplit_orthosteno.csv`: 28 bottom-side diodes plus reset switch. The module and key switches are hand fitted.
- `prototype/back-plate-gerbers.zip`, `mx-choc-plate-gerbers.zip`, `alps-plate-gerbers.zip`: copper-free mechanical plates.
- `prototype/manifest.json`: KiCad version and exact source/output hashes.

The main PCB has **28 plated slots, 1.47 x 2.051378 mm**, and **56 non-plated slots, 1.75 x 2.17 mm**. Drill outputs use routed Excellon slots, not overlapping round drill hits. Annular copper around the plated switch slots is nominally 0.39 mm. Ask the fabricator to retain the specified slot geometry, and examine its CAM preview before ordering a small prototype.

Design rules now require 0.20 mm copper clearance and track width, 0.30 mm copper-to-edge/NPTH clearance, 0.25 mm hole clearance and hole-to-hole spacing, 0.15 mm via annular width and silk clearance. These are based on conservative values for a two-layer, 1 oz, 1.6 mm FR-4 prototype; final acceptance still belongs to the selected fabricator. See [JLCPCB capabilities](https://jlcpcb.com/capabilities/pcb-capabilities).

Diodes are [1N4148W, C81598](https://jlcpcb.com/partdetail/C81598). Their cathode stripe must land on **pad 1 / the row net** (the marked side). The reset part is [TS-1187A-B-A-B, C318884](https://jlcpcb.com/partdetail/C318884), now with its matching KiCad footprint. The position export uses KiCad's bottom-side rotation convention. Verify all cathode stripes in the assembler's visual preview; an exported angle alone cannot establish their library's rotation convention. No order has been submitted.

`gerber/`, `assembly/` and `project.db` are retained historical/import inputs. Only `prototype/` is the current generated package. The small `assembly/` BOM/POS inputs have the reset footprint name corrected and are checked against the current board; the new placement CSV is independently exported by KiCad.

Regenerate with `python3 scripts/export_fabrication.py`. It refuses to export if ERC, any board's DRC, native main-board parity, or the logical/firmware/assembly check fails. It does not test powered hardware, switch fit, manufacturer CAM or enclosure fit.
