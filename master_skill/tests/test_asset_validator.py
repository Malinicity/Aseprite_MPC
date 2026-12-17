import importlib.util
import json
import struct
import tempfile
import unittest
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("validate_assets", ROOT / "scripts/validate_assets.py")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


class ValidatorTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        (self.root / "characters").mkdir()
        # Aseprite file-header sanity fixture (not a fully parsable sprite).
        header = bytearray(128)
        struct.pack_into("<IHHHHH", header, 0, 128, 0xA5E0, 1, 16, 16, 32)
        (self.root / "characters/hero.aseprite").write_bytes(header)
        im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
        for x in range(4, 12):
            for y in range(3, 13):
                im.putpixel((x, y), (64, 120, 200, 255) if y < 8 else (24, 40, 70, 255))
        im.save(self.root / "characters/hero.png")
        self.manifest = {"schema_version": "aseprite_master.asset_manifest.v1", "asset_id": "test_hero",
                         "profile": "snes_hd", "source_aseprite": "characters/hero.aseprite",
                         "files": [{"path": "characters/hero.png", "kind": "png", "width": 16, "height": 16, "require_transparency": True, "max_colors": 4}],
                         "animations": [], "palette": {"enforce": False},
                         "review": {"art_approved": False, "godot_imported": False}}

    def test_technical_pass_does_not_claim_art_release(self):
        result = mod.validate(self.manifest, self.root)
        self.assertTrue(result["technical_passed"], result["errors"])
        self.assertFalse(result["release_ready"])
        self.assertTrue(any("Art approval" in w for w in result["warnings"]))

    def test_missing_source_fails(self):
        (self.root / "characters/hero.aseprite").unlink()
        self.assertFalse(mod.validate(self.manifest, self.root)["technical_passed"])

    def test_fake_source_header_rejected(self):
        (self.root / "characters/hero.aseprite").write_bytes(b"not aseprite" + bytes(120))
        self.assertTrue(any("magic" in e for e in mod.validate(self.manifest, self.root)["errors"]))

    def test_absolute_and_parent_traversal_rejected(self):
        for raw in ("../outside.png", "C:/secret.png", "/tmp/secret.png"):
            with self.assertRaises(ValueError):
                mod.safe_file(self.root, raw)

    def test_canvas_dimensions_must_match(self):
        self.manifest["files"][0]["width"] = 18
        self.assertFalse(mod.validate(self.manifest, self.root)["technical_passed"])

    def test_palette_enforced(self):
        self.manifest["palette"] = {"enforce": True, "allowed_hex": ["#FFFFFF"]}
        self.assertFalse(mod.validate(self.manifest, self.root)["technical_passed"])

    def test_blank_asset_rejected(self):
        Image.new("RGBA", (16, 16), (0, 0, 0, 0)).save(self.root / "characters/hero.png")
        self.assertTrue(any("blank" in e for e in mod.validate(self.manifest, self.root)["errors"]))

    def test_opaque_sprite_required_transparency(self):
        Image.new("RGBA", (16, 16), (12, 20, 30, 255)).save(self.root / "characters/hero.png")
        self.assertTrue(any("transparency required" in e for e in mod.validate(self.manifest, self.root)["errors"]))

    def test_duplicate_walk_frames_are_not_an_animation(self):
        frame = Image.open(self.root / "characters/hero.png")
        frame.save(self.root / "characters/hero2.png")
        self.manifest["animations"] = [{"tag": "walk_s", "loop": True, "frame_files": ["characters/hero.png", "characters/hero2.png"], "durations_ms": [100, 100]}]
        self.assertTrue(any("all frames identical" in e for e in mod.validate(self.manifest, self.root)["errors"]))

    def test_metadata_out_of_bounds(self):
        meta = {"frames": [{"frame": {"x": 10, "y": 10, "w": 20, "h": 20}, "duration": 100}], "meta": {"frameTags": [{"name":"idle", "from":0,"to":0}]}}
        (self.root / "characters/meta.json").write_text(json.dumps(meta), encoding="utf-8")
        self.manifest["files"].append({"path": "characters/meta.json", "kind": "spritesheet_json", "sheet_path": "characters/hero.png"})
        self.assertTrue(any("outside sheet" in e for e in mod.validate(self.manifest, self.root)["errors"]))

    def test_valid_metadata(self):
        meta = {"frames": [{"frame": {"x": 0, "y": 0, "w": 16, "h": 16}, "duration": 100}], "meta": {"frameTags": [{"name":"idle", "from":0,"to":0}]}}
        (self.root / "characters/meta.json").write_text(json.dumps(meta), encoding="utf-8")
        self.manifest["files"].append({"path": "characters/meta.json", "kind": "spritesheet_json", "sheet_path": "characters/hero.png"})
        self.assertTrue(mod.validate(self.manifest, self.root)["technical_passed"])


    def test_release_requires_mcp_readback_even_with_visual_approval(self):
        self.manifest["review"] = {
            "art_approved": True, "godot_imported": True,
            "mcp_readback_ok": False, "evidence": ["qa/frame_actual.png"], "blockers": []
        }
        self.assertFalse(mod.validate(self.manifest, self.root)["release_ready"])

    def test_unresolved_blocker_forbids_release(self):
        self.manifest["review"] = {
            "art_approved": True, "godot_imported": True,
            "mcp_readback_ok": True, "evidence": ["qa/frame_actual.png"],
            "blockers": [{"issue": "unreadable silhouette"}]
        }
        self.assertFalse(mod.validate(self.manifest, self.root)["release_ready"])

    def test_explicit_attestations_needed_for_release(self):
        self.manifest["review"] = {
            "art_approved": True, "godot_imported": True,
            "mcp_readback_ok": True, "evidence": ["qa/frame_actual.png"], "blockers": []
        }
        result = mod.validate(self.manifest, self.root)
        self.assertTrue(result["release_ready"])
        self.assertTrue(result["release_attestation_self_reported"])

    def test_malformed_review_cannot_release(self):
        self.manifest["review"] = []
        result = mod.validate(self.manifest, self.root)
        self.assertFalse(result["release_ready"])
        self.assertIn("review must be a JSON object", result["errors"])

    def test_partial_alpha_emits_warning(self):
        im = Image.open(self.root / "characters/hero.png")
        im.putpixel((8, 8), (100, 100, 100, 128))
        im.save(self.root / "characters/hero.png")
        self.assertTrue(any("partial-alpha" in w for w in mod.validate(self.manifest, self.root)["warnings"]))


if __name__ == "__main__":
    unittest.main()
