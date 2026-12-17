import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("verify_skill", ROOT / "scripts/verify_skill.py")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


class SkillStructureTests(unittest.TestCase):
    def test_links_and_tool_inventory(self):
        self.assertEqual([], mod.check())

    def test_complete_operational_refs(self):
        text = (ROOT / "SKILL.md").read_text(encoding="utf8")
        for phrase in ("health_check", "get_sprite_info", "render_preview", "validate_loop", "Godot", "placeholder", "ASEPRITE_MCP_ALLOW_ABSOLUTE", "snes-hd-style", "eastward-cinematic-style"):
            self.assertIn(phrase, text)

    def test_audit_identifies_inability_to_test_real_editor(self):
        text = (ROOT / "references/forensic-audit.md").read_text(encoding="utf8")
        self.assertIn("NO se ejecutaron", text)
        self.assertIn("ebf1f2bc16d8a59211e03a7ed44b545699697270", text)


if __name__ == "__main__":
    unittest.main()
