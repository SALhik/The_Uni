#!/usr/bin/env python3
"""Regression checks for assembly identity, duplicate references and release staging."""
import csv
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch
import check_design
import check_manufacturing
import export_fabrication
from check_design import ROOT, audit_assembly
from export_fabrication import publish_package, release_status


class AssemblyChecks(unittest.TestCase):
    def test_approved_parts(self):
        self.assertEqual(audit_assembly(ROOT / 'jlcpcb/assembly'), [])

    def test_faults_rejected(self):
        for filename, field, value in [
            ('BOM', 'LCSC', 'C_INVALID'), ('BOM', 'Footprint', 'WRONG'),
            ('BOM', 'Designator', 'SW1,SW1'), ('BOM', 'Designator', 'UNKNOWN'),
            ('POS', 'Package', 'WRONG'), ('POS', 'Mid X', '0'),
            ('POS', 'Rotation', '90'), ('POS', 'Layer', 'top'),
            ('POS', 'Designator', 'D2'),
        ]:
            with self.subTest(field=field, file=filename), tempfile.TemporaryDirectory() as tmp:
                folder = Path(tmp)
                for name in ('BOM', 'POS'):
                    shutil.copyfile(ROOT / f'jlcpcb/assembly/{name}-unisplit_orthosteno.csv', folder / f'{name}-unisplit_orthosteno.csv')
                target = folder / f'{filename}-unisplit_orthosteno.csv'
                with target.open() as stream:
                    reader = csv.DictReader(stream); fields = reader.fieldnames; rows = list(reader)
                rows[0][field] = value
                with target.open('w', newline='') as stream:
                    writer = csv.DictWriter(stream, fieldnames=fields); writer.writeheader();writer.writerows(rows)
                self.assertTrue(audit_assembly(folder))

    def test_pcb_identity_rejected(self):
        board = check_design.sexpr(ROOT / 'unisplit_orthosteno.kicad_pcb')
        fps = {next(p[2] for p in check_design.children(fp, 'property') if p[1] == 'Reference'): fp for fp in check_design.children(board, 'footprint')}
        fps['D1'][1] = 'wrong:footprint'
        self.assertTrue(audit_assembly(ROOT / 'jlcpcb/assembly', fps))


class ManufacturingChecks(unittest.TestCase):
    def test_current_geometry(self):
        self.assertTrue(check_manufacturing.audit_manufacturing()['passed'])

    def test_original_slot_and_alps_hole_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            shutil.copyfile(ROOT / 'unisplit_orthosteno.kicad_pcb', root / 'unisplit_orthosteno.kicad_pcb')
            shutil.copytree(ROOT / 'Case', root / 'Case', ignore=shutil.ignore_patterns('*.stl','*.FCStd','*.blend'))
            path = root / 'unisplit_orthosteno.kicad_pcb'
            path.write_text(path.read_text().replace('(drill 2.06)', '(drill oval 2.051378 1.47)', 1))
            path = root / 'Case/switchplate/Alps/alps-plate.kicad_pcb'
            path.write_text(path.read_text().replace('(drill 2.2)', '(drill 4.3)', 1))
            with patch.object(check_manufacturing, 'ROOT', root):
                result = check_manufacturing.audit_manufacturing()
            self.assertFalse(result['passed'])
            self.assertTrue(any('plated slot' in e for e in result['errors']))
            self.assertTrue(any('M2 hole' in e for e in result['errors']))
            self.assertEqual(result['plated_slots'], 1)
            self.assertEqual(result['plated_shared_holes'], 27)

    def test_shared_hole_land_altered_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            shutil.copyfile(ROOT / 'unisplit_orthosteno.kicad_pcb', root / 'unisplit_orthosteno.kicad_pcb')
            shutil.copytree(ROOT / 'Case', root / 'Case', ignore=shutil.ignore_patterns('*.stl','*.FCStd','*.blend'))
            path = root / 'unisplit_orthosteno.kicad_pcb'
            path.write_text(path.read_text().replace('(size 2.84 2.84)', '(size 3.00 3.00)', 1))
            with patch.object(check_manufacturing, 'ROOT', root):
                result = check_manufacturing.audit_manufacturing()
            self.assertFalse(result['passed'])
            self.assertEqual(result['plated_shared_holes'], 27)
            self.assertTrue(any('shared switch holes' in e for e in result['errors']))

    def test_npth_locator_slot_missing_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            shutil.copyfile(ROOT / 'unisplit_orthosteno.kicad_pcb', root / 'unisplit_orthosteno.kicad_pcb')
            shutil.copytree(ROOT / 'Case', root / 'Case', ignore=shutil.ignore_patterns('*.stl','*.FCStd','*.blend'))
            path = root / 'unisplit_orthosteno.kicad_pcb'
            path.write_text(path.read_text().replace('(drill oval 2.17 1.75)', '(drill oval 2.00 1.60)', 1))
            with patch.object(check_manufacturing, 'ROOT', root):
                result = check_manufacturing.audit_manufacturing()
            self.assertFalse(result['passed'])
            self.assertEqual(result['npth_locator_slots'], 55)
            self.assertTrue(any('NPTH locator slots' in e for e in result['errors']))

    def test_alps_stale_m4_metadata_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            shutil.copyfile(ROOT / 'unisplit_orthosteno.kicad_pcb', root / 'unisplit_orthosteno.kicad_pcb')
            shutil.copytree(ROOT / 'Case', root / 'Case', ignore=shutil.ignore_patterns('*.stl','*.FCStd','*.blend'))
            path = root / 'Case/switchplate/Alps/alps-plate.kicad_pcb'
            path.write_text(path.read_text().replace(
                '(descr "Mounting Hole 2.2mm, M2, DIN965")', '(descr "Mounting Hole 4.3mm, M4, DIN965")', 1))
            with patch.object(check_manufacturing, 'ROOT', root):
                result = check_manufacturing.audit_manufacturing()
            self.assertFalse(result['passed'])
            self.assertTrue(any('claims' in e and '4.3' in e for e in result['errors']))

    def _controller_fault(self, footprint, old, new):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            shutil.copyfile(ROOT / 'unisplit_orthosteno.kicad_pcb', root / 'unisplit_orthosteno.kicad_pcb')
            shutil.copytree(ROOT / 'Case', root / 'Case', ignore=shutil.ignore_patterns('*.stl','*.FCStd','*.blend'))
            path = root / 'unisplit_orthosteno.kicad_pcb'
            text = path.read_text()
            start = text.index(f'(footprint "{footprint}"')
            at = text.index(old, start)
            path.write_text(text[:at] + new + text[at + len(old):])
            with patch.object(check_manufacturing, 'ROOT', root):
                return check_manufacturing.audit_manufacturing()

    def test_through_hole_controller_part_rejected(self):
        result = self._controller_fault('uni-footprints:SOIC-8_5.3x5.3mm_P1.27mm', '(attr smd)', '(attr through_hole)')
        self.assertFalse(result['passed'])
        self.assertTrue(any('U2: assembled part must be SMT' in e for e in result['errors']))

    def test_drilled_pad_on_smt_part_rejected(self):
        result = self._controller_fault('uni-footprints:SOT-23-5', '(pad "1" smd roundrect',
                                        '(pad "1" thru_hole roundrect\n\t\t\t(drill 0.3)')
        self.assertFalse(result['passed'])
        self.assertTrue(any('U3: unexpected drilled pads' in e for e in result['errors']))

    def test_usb_shield_slot_missing_rejected(self):
        result = self._controller_fault('uni-footprints:USB_C_Receptacle_HRO_TYPE-C-31-M-12',
                                        '(drill oval 0.6 1.7)', '(drill 0.6)')
        self.assertFalse(result['passed'])
        self.assertTrue(any('USB-C shield slots' in e for e in result['errors']))

    def test_no_stale_outputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp);old=root/'release';new=root/'staging/package'
            old.mkdir();new.mkdir(parents=True)
            (old/'stale.gtl').write_text('stale');(new/'new.gtl').write_text('new')
            publish_package(new, old)
            self.assertEqual([p.name for p in old.iterdir()], ['new.gtl'])

    def test_publish_rollback(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp);old=root/'release';new=root/'staging/package'
            old.mkdir();new.mkdir(parents=True);(old/'old.gtl').write_text('keep')
            rename = Path.rename
            def fail_staging(self, target):
                if self == new:
                    raise OSError('injected publishing failure')
                return rename(self, target)
            with patch.object(Path, 'rename', fail_staging):
                with self.assertRaises(OSError):publish_package(new, old)
            self.assertEqual((old/'old.gtl').read_text(), 'keep')


class ExportProvenanceChecks(unittest.TestCase):
    def test_dirty_tree_rejected_without_allow_dirty(self):
        with self.assertRaises(ValueError):
            release_status(dirty=True, allow_dirty=False)

    def test_dirty_tree_allowed_with_flag(self):
        self.assertEqual(release_status(dirty=True, allow_dirty=True), 'engineering: uncontrolled working tree')

    def test_clean_tree_controlled(self):
        self.assertEqual(release_status(dirty=False, allow_dirty=False), 'controlled: clean working tree')


if __name__ == '__main__':
    unittest.main()
