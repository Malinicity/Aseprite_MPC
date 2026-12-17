import importlib.util
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("audit_malloy_checkout", ROOT / "scripts/audit_malloy_checkout.py")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


class AuditCheckoutTests(unittest.TestCase):
    def test_refuses_missing_checkout(self):
        with tempfile.TemporaryDirectory() as tmp:
            report = mod.audit(Path(tmp))
            self.assertFalse(report["passed"])

    def test_detects_tool_doc_drift(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / "docs").mkdir()
            tools = base / "src/aseprite_mcp/tools"
            tools.mkdir(parents=True)
            (base / "docs/TOOLS.md").write_text("### `create_sprite`\n", encoding="utf8")
            (tools / "sprite.py").write_text("def create_sprite():\n  pass\n", encoding="utf8")
            report = mod.audit(base)
            self.assertFalse(report["passed"])
            self.assertTrue(any("reference changed" in x for x in report["issues"]))

    def test_detects_undocumented_missing_implementation(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / "docs").mkdir()
            tools = base / "src/aseprite_mcp/tools"
            tools.mkdir(parents=True)
            (base / "docs/TOOLS.md").write_text("### `made_up_tool`\n", encoding="utf8")
            (tools / "sprite.py").write_text("def create_sprite():\n  pass\n", encoding="utf8")
            self.assertIn("made_up_tool", mod.audit(base)["missing_tool_names"])
