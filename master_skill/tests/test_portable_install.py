import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from install_skill import destinations, install, contents


class InstallerTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.home=Path(self.tmp.name)/'home'
        self.home.mkdir()
        self.c1=self.home/'.agents/skills/aseprite-master-skill'
        self.c2=self.home/'.config/opencode/skills/aseprite-master-skill'

    def tearDown(self): self.tmp.cleanup()

    def test_all_user_locations_unique(self):
        ds=destinations(['All'],'user',self.home,None)
        self.assertEqual(len(ds),5)
        self.assertIn(self.c1,ds)
        self.assertNotIn(self.home/'ClaudeDesktop',ds)

    def test_project_shared_once(self):
        project=self.home/'project';project.mkdir()
        ds=destinations(['Codex','Antigravity','OpenCode','Hermes'],'project',self.home,project)
        self.assertEqual(ds,[project/'.agents/skills/aseprite-master-skill'])

    def test_project_claude_code_separate(self):
        project=self.home/'project';project.mkdir()
        ds=destinations(['Codex','ClaudeCode'],'project',self.home,project)
        self.assertEqual(len(ds),2)

    def test_project_requires_project(self):
        with self.assertRaises(ValueError):destinations(['Codex'],'project',self.home,None)

    def test_claude_desktop_only_has_no_path(self):
        self.assertEqual(destinations(['ClaudeDesktop'],'user',self.home,None),[])

    def test_dry_run_has_no_writes(self):
        result=install(ROOT,[self.c1],dry_run=True)
        self.assertEqual(result['installed'],[])
        self.assertFalse(self.c1.exists())

    def test_install_full_package_with_matching_hashes(self):
        result=install(ROOT,[self.c1])
        self.assertEqual(len(result['installed']),1)
        self.assertEqual(contents(self.c1),contents(ROOT))

    def test_second_install_requires_replace(self):
        install(ROOT,[self.c1])
        with self.assertRaises(FileExistsError):install(ROOT,[self.c1])

    def test_replace_installs_current(self):
        install(ROOT,[self.c1]);(self.c1/'README.md').write_text('OLDER EDITION')
        result=install(ROOT,[self.c1],replace=True)
        self.assertEqual((self.c1/'README.md').read_bytes(),(ROOT/'README.md').read_bytes())
        self.assertFalse(list((self.c1.parent).glob('.aseprite-rollback-*')))

    def test_rejects_other_skill(self):
        self.c1.mkdir(parents=True);(self.c1/'SKILL.md').write_text('---\nname: another-skill\n---\n')
        with self.assertRaises(ValueError):install(ROOT,[self.c1],replace=True)
        self.assertIn('another-skill',(self.c1/'SKILL.md').read_text())

    def test_mixed_targets_no_partial_when_existing(self):
        self.c2.mkdir(parents=True);(self.c2/'other.txt').write_text('keep')
        with self.assertRaises(FileExistsError):install(ROOT,[self.c1,self.c2])
        self.assertFalse(self.c1.exists())
        self.assertEqual((self.c2/'other.txt').read_text(),'keep')

    def test_failed_second_staging_keeps_old_first(self):
        install(ROOT,[self.c1]);(self.c1/'README.md').write_text('OLD')
        import shutil
        real=shutil.copytree
        calls=[0]
        def failed(src,dst,*args,**kwargs):
            calls[0]+=1
            if calls[0]==2:raise OSError('simulated failure')
            return real(src,dst,*args,**kwargs)
        with patch('install_skill.shutil.copytree',side_effect=failed):
            with self.assertRaises(OSError):install(ROOT,[self.c1,self.c2],replace=True)
        self.assertEqual((self.c1/'README.md').read_text(),'OLD')
        self.assertFalse(self.c2.exists())

    def test_failed_second_move_rolls_back_first(self):
        install(ROOT,[self.c1]);(self.c1/'README.md').write_text('OLD')
        real=Path.rename
        stages=[0]
        def patched(p,dest):
            if '.aseprite-stage-' in p.name:
                stages[0]+=1
                if stages[0]==2:raise OSError('simulated move failure')
            return real(p,dest)
        with patch.object(Path,'rename',patched):
            with self.assertRaises(OSError):install(ROOT,[self.c1,self.c2],replace=True)
        self.assertEqual((self.c1/'README.md').read_text(),'OLD')
        self.assertFalse(self.c2.exists())

    def test_recursive_destination_refused(self):
        with self.assertRaises(ValueError):install(ROOT,[ROOT/'bad/aseprite-master-skill'])

    def test_symlinked_target_refused(self):
        self.c1.parent.mkdir(parents=True)
        try:self.c1.symlink_to(self.home,target_is_directory=True)
        except OSError:self.skipTest('No symlink permission')
        with self.assertRaises(ValueError):install(ROOT,[self.c1])


if __name__=='__main__':unittest.main()
