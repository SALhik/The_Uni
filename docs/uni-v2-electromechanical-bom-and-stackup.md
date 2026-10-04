# Uni v2 Electromechanical BOM and Stack-Up

## Purpose and scope

This is the controlled top-level electromechanical bill of materials and mechanical stack-up for one assembled Uni v2 KB2040 keyboard: carrier PCB, KB2040 module, module headers/sockets, key switches, switch plates, backplate, fasteners, keycaps, USB cable, module insulation, and enclosure. It answers [F-05](uni-v2-design-review-2026-09-22.md) (electromechanical BOM/AVL incomplete) and, for the stack-up drawing, [F-03](uni-v2-design-review-2026-09-22.md) (universal switch footprint not physically qualified).

The controlled, machine-readable line items are in [`jlcpcb/assembly/electromechanical-avl.json`](../jlcpcb/assembly/electromechanical-avl.json). That file is authoritative for manufacturer, part number, approved alternates, revision, critical dimensions (each with its own repo source citation), material/finish, quantity per assembly, and a `qualification` state (`qualified`, `pending-physical-validation`, or `decision-required`) per item. This document explains the stack-up and the engineering-change rule; it does not duplicate the AVL's per-item data.

The diode and reset-switch SMT identities remain solely controlled by [`jlcpcb/assembly/approved-parts.json`](../jlcpcb/assembly/approved-parts.json), which `scripts/export_fabrication.py` checks against the schematic, PCB, and generated BOM/POS files. The electromechanical AVL references those two parts for full-stack visibility; it does not restate or override their identity.

## Item list and qualification state

| Item | Manufacturer / MPN | Qualification | AVL id |
| --- | --- | --- | --- |
| Carrier PCB (unisplit_orthosteno) | internal design, fabricated at JLCPCB | pending-physical-validation | `carrier-pcb` |
| MX/Choc switch plate | internal design, fabricated at JLCPCB | pending-physical-validation | `mx-choc-switch-plate` |
| Alps switch plate | internal design, fabricated at JLCPCB | pending-physical-validation | `alps-switch-plate` |
| Backplate | internal design, fabricated at JLCPCB | pending-physical-validation | `backplate` |
| KB2040 module | Adafruit Industries, product 5302 | pending-physical-validation | `kb2040-module` |
| Module header/socket pair | decision-required | decision-required | `kb2040-header-socket-pair` |
| MX switch (28x) | decision-required | decision-required | `switch-mx` |
| Alps switch (28x) | decision-required | decision-required | `switch-alps` |
| Choc switch (28x) | decision-required | decision-required | `switch-choc` |
| Keycaps (28x) | decision-required | decision-required | `keycaps` |
| M2 screws (6x) | decision-required | decision-required | `m2-screws` |
| M2 standoffs (6x) | decision-required | decision-required | `m2-standoffs` |
| M2 washers (0x, use undecided) | decision-required | decision-required | `m2-washers` |
| USB-C cable | decision-required | decision-required | `usb-cable` |
| Module mounting insulator | decision-required | decision-required | `module-mounting-insulator` |
| Enclosure | decision-required, no qualified revision | decision-required | `enclosure` |
| Diode 1N4148W (28x) | see `jlcpcb/assembly/approved-parts.json` | pending-physical-validation | `diode` |
| Reset switch TS-1187A-B-A-B | see `jlcpcb/assembly/approved-parts.json` | pending-physical-validation | `reset-switch` |

No item in this table is marked `qualified`. Every mechanical/electronic dimension currently comes from a design file, an official manufacturer CAD model, or a documented assumption, not from a measured and dry-fitted purchased part (see each AVL item's `qualification_evidence_required` list). The switch, header/socket, fastener, keycap, cable, module insulator, and enclosure items have no manufacturer part number recorded anywhere in this repository and are `decision-required`: they must not be treated as ordered or production-ready, and no plausible-looking part number may be substituted for the recorded state without going through the qualification evidence listed in the AVL.

## Stack-up drawing description

The open-sided sandwich prototype stack, bottom to top, is: backplate -> (12 mm M2 standoffs) -> carrier PCB -> (2.54 mm insulating header/socket) -> KB2040 module, with the switch plate mounted on the carrier's top side carrying the key switches. All heights below are the design allowance recorded in [`Case/README.md`](../Case/README.md) ("KB2040 mounting allowance") and [`reports/fixes/mechanical-allowance.json`](../reports/fixes/mechanical-allowance.json); none of them is a measured, purchased-part-verified dimension yet (`Case/README.md`: "These dimensions define an assembly target, not a verified fit of purchased headers or cables").

| Datum-to-datum height | Value | Source |
| --- | --- | --- |
| Carrier bottom to module underside | 2.54 mm (insulating header/socket spacing) | `Case/README.md`; `reports/fixes/mechanical-allowance.json` `assumed_module_spacing` |
| Carrier bottom to back-plate top | 12 mm (M2 standoffs) | `Case/README.md`; `reports/fixes/mechanical-allowance.json` `assumed_backplate_spacing` |
| Module's furthest component from carrier | 7.31 mm | `Case/README.md` |
| Remaining nominal clearance to back plate | 4.69 mm | `Case/README.md`; `reports/fixes/mechanical-allowance.json` `nominal_component_clearance` |
| USB plug overmold, centered on receptacle, open sides | at most 8 mm | `Case/README.md`; `reports/fixes/mechanical-allowance.json` `maximum_assumed_plug_overmold_height` |

Underlying KB2040 module dimensions (source: `Case/README.md`; `reports/fixes/mechanical-allowance.json`, citing Adafruit's official CAD model at `https://github.com/adafruit/Adafruit_CAD_Parts/tree/main/5302%20KB2040`, `model_sha256` pinned in that file):

- module board: 33.02 x 17.78 mm, 1.57 mm thick;
- module underside to top of USB receptacle: 4.77 mm total height;
- USB receptacle extends approximately 1.153 mm beyond the module's USB edge.

Carrier, switch plate, and backplate board thickness is 1.6 mm each (source: `unisplit_orthosteno-job.gbrjob`, `alps-plate-job.gbrjob`, `mx-choc-plate-job.gbrjob`, `back-plate-job.gbrjob` `GeneralSpecs.BoardThickness`, and each board's `.kicad_pcb` `general.thickness`).

### Tolerances

No dimensional tolerance for the sandwich stack (module spacing, backplate spacing, screw engagement) is recorded in this repository beyond the PCB fabrication tolerances already controlled in [`jlcpcb/README.md`](../jlcpcb/README.md) (0.20 mm copper clearance/track width, 0.30 mm copper-to-edge/NPTH clearance, 0.25 mm hole clearance/spacing, 0.15 mm via annular width/silk clearance) and JLCPCB's own board-thickness tolerance for a 1.6 mm order (see the [JLCPCB capabilities page](https://jlcpcb.com/capabilities/pcb-capabilities) already linked from `jlcpcb/README.md`). Mechanical stack tolerance (module height, standoff height, fastener length) is a `decision-required` gap: it depends on the purchased header/socket, standoff, and screw parts in the electromechanical AVL and cannot be stated as a number until those items leave `decision-required`.

### Screw engagement and torque

- Fasteners are M2, with a maximum 3.8 mm bearing/body diameter at the carrier and switch plate; larger screw heads, washers, or hex spacers need a separate clearance check (`Case/README.md`).
- Do not countersink the plated carrier mounting holes (`Case/README.md`; `docs/revision-acceptance.md`).
- Screw length/engagement must be verified so installed screws do not bottom out in the standoff, clamp a conductor, or intrude into keycap travel (`docs/revision-acceptance.md`).
- No torque value is recorded anywhere in this repository. It is `decision-required` and must be set from the specific M2 screw/standoff material once those AVL items leave `decision-required`; do not fabricate a torque figure in advance of that part selection.

### Insulation requirements

- The KB2040 module is mounted with its components facing away from the carrier PCB, on through-hole headers/sockets with an insulating spacer; do not solder the module's castellations flat onto the carrier (`Case/README.md`).
- The insulating spacer must clear solder-tail protrusion; this clearance is not yet measured against a purchased header (`Case/README.md`; AVL item `module-mounting-insulator`).

### Grounding and ESD policy (F-07)

- **Mounting hardware is functional ground.** The six plated carrier holes are bonded to `GND` by design, so metal screws and standoffs are deliberately part of the ground system, not an accident of plating. They are the intended discharge path from the stack to the module ground and, through the KB2040's USB-C shell and cable shield, to the host. Do not insulate them from the carrier, and do not leave a metal part of the stack floating: any conductive plate, bracket or enclosure part must either bond to a mounting hole or be fully insulated from every conductor.
- **Plates stay non-conductive.** The switch plates and backplate are copper-free FR-4 by design (`Case/README.md`); a metal plate is an engineering change requiring its own bonding and ESD evaluation.
- **Keepouts.** Trim header and switch solder tails so they cannot reach the backplate or any enclosure part through the 4.69 mm module clearance (see the stack-up above); no loose fastener, washer or tail may bridge `GND`, `+3V3` or a signal pad. The bottom-side test pads, U1 header and exposed diode lands must be covered by the backplate or enclosure in use.
- **Test level.** Unless the product owner records a different target, qualify the final enclosure and cable assembly to IEC 61000-4-2 at **±4 kV contact and ±8 kV air**, the level EN 55035 applies to consumer multimedia equipment. Discharge points: keycaps and key gaps, reset access, the USB plug/shell, every accessible screw, plate edges and enclosure seams. Pass: no damage, no stuck or phantom keys, no reset loop, no settings corruption; a self-recovering reset or USB re-enumeration is acceptable, a state needing unplugging is not.
- **If it fails.** Matrix or reset upset: evaluate local series resistors and low-capacitance clamps at the module header, re-checking matrix settling against the 5 ms debounce. USB-port failure: protection must sit at the connector, so it needs a protected module/receptacle design, not parts on this carrier.

### USB strain-relief envelope

The USB-C plug overmold must be at most 8 mm tall, centered on the receptacle, with open sides in the current open-sided sandwich design (`Case/README.md`; `reports/fixes/mechanical-allowance.json` `maximum_assumed_plug_overmold_height`). No cable is currently selected (AVL item `usb-cable`, `decision-required`); the 8 mm figure is the design allowance the eventual cable must be measured against, not a specification the cable already meets.

## Engineering-change rule

Substituting any of the following is an engineering change and requires fit revalidation against this stack-up before it can be treated as production-ready: module header or socket, key switch, fastener (screw, standoff, or washer), switch plate, backplate, USB cable, module mounting insulator, enclosure revision, or KB2040 module revision. Revalidation means re-running the applicable checks in `docs/uni-v2-design-review-2026-09-22.md` section 9 (physical validation before production) for the changed item and updating its entry in `jlcpcb/assembly/electromechanical-avl.json`, including its `qualification` state and `qualification_evidence_required` list. A substitution is not authorized by editing the AVL's manufacturer/MPN fields alone.
