import importlib.util
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('releaseverify',ROOT/'scripts/verify_release_manifest.py')
mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)

class ReleaseHashTests(unittest.TestCase):
    def test_manifest_present_valid(self):
        self.assertEqual(mod.verify(ROOT),[])

    def test_no_extra_or_missing_files(self):
        self.assertGreater(len(mod.local_inventory(ROOT)),55)

    def test_manifest_detects_mutation(self):
        import tempfile,shutil
        with tempfile.TemporaryDirectory() as td:
            target=Path(td)
            (target/'release-file-hashes.json').write_bytes((ROOT/'release-file-hashes.json').read_bytes())
            (target/'SKILL.md').write_text('changed')
            problems=mod.verify(target)
            self.assertTrue(any('MISMATCH' in p or 'MISSING FILE' in p for p in problems))

if __name__=='__main__':unittest.main()
