#!/usr/bin/env python3
"""Supplier hole rules, assembly stack registration and footprint coverage."""
from collections import Counter
from pathlib import Path
import re
from check_design import ROOT, sexpr, children, first

# Carrier release geometry, derived from uni-footprints.pretty/MX-Alps-Choc-nolargehole.kicad_mod
# and cross-checked against jlcpcb/prototype/main/drill-report.txt.
SHARED_HOLE_DRILL_MM = 2.06
SHARED_HOLE_LAND_MM = 2.84
NPTH_LOCATOR_SLOT_AXES_MM = (1.75, 2.17)
MOUNTING_HOLE_DRILL_MM = 2.2
EXPECTED_SHARED_HOLES = 28
EXPECTED_NPTH_LOCATOR_SLOTS = 56
EXPECTED_MOUNTING_HOLES = 6
# Rev B carries the RP2040 circuit directly: everything except the key switches and the mounting
# holes is machine-placed SMT. The only drilled pads allowed on assembled parts are the RP2040
# exposed-pad thermal vias and the USB-C receptacle's shield tabs and locating pegs.
HAND_SOLDERED_PREFIXES = ('MX', 'H', 'LOGO')
ALLOWED_DRILLED_PADS = {'U1': {'57'}, 'J1': {'SH', ''}}
USB_SHIELD_SLOTS = 4


def _pad_size(pad):
    size = first(pad, 'size')
    return [float(v) for v in size[1:]] if size else []


def _mm_claims(*texts):
    """Distinct mm sizes named in footprint identity/description/tag/value text."""
    claims = set()
    for text in texts:
        if not text:
            continue
        claims.update(round(float(m), 2) for m in re.findall(r'(\d+(?:\.\d+)?)\s*mm', text))
    return claims


def audit_manufacturing():
    errors = []
    board = sexpr(ROOT / 'unisplit_orthosteno.kicad_pcb')
    mounts = set()
    refs = Counter()
    plated_shared_holes = 0
    plated_slots = 0
    usb_shield_slots = 0
    npth_locator_slots = 0
    mounting_holes = 0
    for fp in children(board, 'footprint'):
        props = {x[1]: x[2] for x in children(fp, 'property')}
        ref = props['Reference']
        refs[ref] += 1
        if ref.startswith('H'):
            at = first(fp, 'at')
            mounts.add((round(float(at[1]), 5), round(float(at[2]), 5)))
        if ref != 'LOGO1' and not any(first(x, 'layer') in (['layer', 'F.CrtYd'], ['layer', 'B.CrtYd']) for x in fp if isinstance(x, list)):
            errors.append(f'{ref}: missing component courtyard')
        if ref.startswith(('TP', 'FID')):
            for pad in children(fp, 'pad'):
                if pad[2] != 'smd':
                    errors.append(f'{ref}: test pad/fiducial must be SMD-only, found {pad[2]} pad {pad[1]!r}')
        if not ref.startswith(HAND_SOLDERED_PREFIXES) and not ref.startswith(('TP', 'FID')):
            if 'smd' not in first(fp, 'attr'):
                errors.append(f'{ref}: assembled part must be SMT, found {first(fp, "attr")[1:]}')
            drilled = {pad[1] for pad in children(fp, 'pad') if first(pad, 'drill')}
            unexpected = drilled - ALLOWED_DRILLED_PADS.get(ref, set())
            if unexpected:
                errors.append(f'{ref}: unexpected drilled pads {sorted(unexpected)} on an SMT-assembled part')
        for pad in children(fp, 'pad'):
            pad_type, pad_shape = pad[2], pad[3]
            drill = first(pad, 'drill')
            if pad_type == 'thru_hole' and drill and drill[1] == 'oval':
                if ref == 'J1' and pad[1] == 'SH':
                    usb_shield_slots += 1
                else:
                    plated_slots += 1
                axes = list(map(float, drill[2:4]))
                if max(axes) / min(axes) < 2:
                    errors.append(f'{ref}.{pad[1]}: plated slot length must be at least twice width for JLCPCB')
            elif pad_type == 'thru_hole' and pad_shape == 'circle' and drill:
                size = _pad_size(pad)
                if (abs(float(drill[1]) - SHARED_HOLE_DRILL_MM) < 1e-6
                        and size and all(abs(s - SHARED_HOLE_LAND_MM) < 1e-6 for s in size)):
                    plated_shared_holes += 1
            if pad_type == 'np_thru_hole' and pad_shape == 'oval' and drill and drill[1] == 'oval':
                axes = tuple(sorted(round(a, 2) for a in map(float, drill[2:4])))
                if axes == tuple(sorted(NPTH_LOCATOR_SLOT_AXES_MM)):
                    npth_locator_slots += 1
            if ref.startswith('H'):
                if drill != ['drill', str(MOUNTING_HOLE_DRILL_MM)]:
                    errors.append(f'{ref}: expected 2.2 mm M2 mounting hole')
                    continue
                mounting_holes += 1
                net = first(pad, 'net')
                if net and net[1] != 'GND':
                    errors.append(f'{ref}: expected mounting hole on net GND, found {net[1]!r}')
    duplicates = sorted(ref for ref, count in refs.items() if count > 1)
    if duplicates:
        errors.append(f'duplicate footprint references: {duplicates}')
    if plated_shared_holes != EXPECTED_SHARED_HOLES:
        errors.append(f'expected {EXPECTED_SHARED_HOLES} plated {SHARED_HOLE_DRILL_MM} mm circular shared switch holes '
                       f'with {SHARED_HOLE_LAND_MM} mm land, found {plated_shared_holes}')
    if plated_slots:
        errors.append(f'expected zero plated (thru_hole) oval/slot drills on the carrier outside the USB-C shield, '
                      f'found {plated_slots}')
    if usb_shield_slots != USB_SHIELD_SLOTS:
        errors.append(f'expected {USB_SHIELD_SLOTS} plated USB-C shield slots on J1, found {usb_shield_slots}')
    if npth_locator_slots != EXPECTED_NPTH_LOCATOR_SLOTS:
        errors.append(f'expected {EXPECTED_NPTH_LOCATOR_SLOTS} routed NPTH locator slots of '
                       f'{NPTH_LOCATOR_SLOT_AXES_MM[0]} x {NPTH_LOCATOR_SLOT_AXES_MM[1]} mm, found {npth_locator_slots}')
    if mounting_holes != EXPECTED_MOUNTING_HOLES:
        errors.append(f'expected {EXPECTED_MOUNTING_HOLES} plated 2.2 mm carrier mounting holes on net GND, '
                       f'found {mounting_holes}')
    checked = []
    for path in sorted((ROOT / 'Case').rglob('*.kicad_pcb')):
        holes = []
        for fp in children(sexpr(path), 'footprint'):
            if 'MountingHole' not in fp[1]:
                continue
            at = first(fp, 'at')
            x, y = map(float, at[1:3])
            if path.stem == 'back-plate':
                x = 303.2125 - x  # The back plate is assembled flipped.
            holes.append((round(x, 5), round(y, 5)))
            fp_props = {p[1]: p[2] for p in children(fp, 'property')}
            descr = first(fp, 'descr')
            tags = first(fp, 'tags')
            claims = _mm_claims(fp[1], descr[1] if descr else '', tags[1] if tags else '', fp_props.get('Value', ''))
            for pad in children(fp, 'pad'):
                drill = first(pad, 'drill')
                if drill != ['drill', '2.2']:
                    errors.append(f'{path.relative_to(ROOT)}: expected 2.2 mm M2 hole')
                elif claims and claims != {round(MOUNTING_HOLE_DRILL_MM, 2)}:
                    errors.append(f'{path.relative_to(ROOT)}: {fp[1]!r} mounting-hole identity/description claims '
                                   f'{sorted(claims)} mm but the drill is 2.2 mm')
        if holes:
            if len(holes) != 6 or set(holes) != mounts:
                errors.append(f'{path.relative_to(ROOT)}: mounting pattern differs from carrier')
            checked.append(str(path.relative_to(ROOT)))
    return {'passed': not errors, 'errors': errors, 'mounting_boards_checked': checked,
            'plated_shared_holes': plated_shared_holes, 'plated_slots': plated_slots,
            'usb_shield_slots': usb_shield_slots,
            'npth_locator_slots': npth_locator_slots, 'mounting_holes': mounting_holes,
            'scope': 'JLCPCB plated-slot ratio, M2 holes/registration, courtyard presence, shared-hole/NPTH-slot '
                     'counts, SMT-only assembled parts, TP/FID SMD-only enforcement and mounting-hole metadata '
                     'agreement; physical fit still required.'}


if __name__ == '__main__':
    import json
    result = audit_manufacturing()
    print(json.dumps(result, indent=2))
    raise SystemExit(not result['passed'])
