"""Regression tests for the v3 Unity/Godot independent engine contract.

All sources are synthetic fixtures. These tests are NOT Editor acceptance tests.
"""
from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
import struct
import tempfile
import unittest
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]


def load(name: str, path: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


val = load("v3_validator", "scripts/validate_assets.py")
unity = load("v3_unity_preflight", "scripts/audit_unity_project.py")


class CrossEngineTests(unittest.TestCase):
    def setUp(self):
        self.work = tempfile.TemporaryDirectory()
        self.addCleanup(self.work.cleanup)
        self.root = Path(self.work.name)
        (self.root / "art").mkdir()
        (self.root / "proof").mkdir()
        (self.root / "out").mkdir()
        # Aseprite header fixture: validates header, not actual Editor readability.
        header = bytearray(128)
        struct.pack_into("<IHHHHH", header, 0, 128, 0xA5E0, 1, 16, 16, 32)
        self.source = self.root / "art" / "hero.aseprite"
        self.source.write_bytes(header)
        self.sha = hashlib.sha256(header).hexdigest()
        pic = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
        for x in range(5, 12):
            for y in range(4, 13):
                pic.putpixel((x, y), (0x40, 0x80, 0xC0, 255) if y < 9 else (0x20, 0x40, 0x60, 255))
        pic.save(self.root / "art/hero.png")
        (self.root / "out/hero.tres").write_text('[gd_resource type="SpriteFrames" format=3]\n[ext_resource path="res://hero.png" type="Texture2D" id="1"]\n[resource]\n',encoding="utf8")
        for fn in ("godot.png", "unity.png", "art.png"):
            (self.root / "proof" / fn).write_bytes(b"synthetic-evidence")
        self.manifest = {
            "schema_version": "aseprite_master.asset_manifest.v2",
            "asset_id": "hero", "profile": "snes_hd", "asset_kind": "character",
            "source_aseprite": "art/hero.aseprite", "source_sha256": self.sha,
            "targets": ["godot4", "unity6"],
            "files": [
                {"path": "art/hero.png", "kind": "png", "width": 16, "height": 16, "require_transparency": True},
                {"path": "out/hero.tres", "kind": "godot_spriteframes"}
            ],
            "palette": {"enforce": False}, "animations": [],
            "engines": {
                "godot4": {"delivery_route": "malloy_spriteframes", "imported": True,
                           "playback_verified": True, "evidence": ["proof/godot.png"]},
                "unity6": {"delivery_route": "native_aseprite_importer", "editor_branch": "6000.6",
                           "render_pipeline": "urp2d", "require_animation": True,
                           "imported": True, "playback_verified": True,
                           "import_audit_report": "out/import.json", "evidence": ["proof/unity.png"]}
            },
            "review": {"art_approved": True, "mcp_readback_ok": True, "critic_independent": True,
                       "blockers": [], "evidence": ["proof/art.png"]}
        }
        self.report = {"schema_version": "aseprite_master.unity_import_audit.v1", "status": "PASS",
                       "errors": [], "asset_path": "Assets/Art/hero.aseprite", "source_sha256": self.sha,
                       "editor_version": "6000.6.8f1", "importer_type": "UnityEditor.U2D.Aseprite.AsepriteImporter",
                       "sprite_count": 4, "animation_clip_count": 2,
                       "render_pipeline": "UnityEngine.Rendering.Universal.UniversalRenderPipelineAsset",
                       "scene_playback_verified": False}
        self.flush_report()

    def flush_report(self):
        (self.root / "out/import.json").write_text(json.dumps(self.report), encoding="utf8")

    def evaluate(self, manifest=None):
        return val.validate(manifest if manifest is not None else self.manifest, self.root)

    def test_both_only_ready_with_both_engine_qa(self):
        res = self.evaluate()
        self.assertEqual([], res["errors"])
        self.assertTrue(res["technical_passed"])
        self.assertTrue(res["release_ready"])
        self.assertTrue(res["engine_ready"]["godot4"]["ready_attested"])
        self.assertTrue(res["engine_ready"]["unity6"]["ready_attested"])
        self.assertTrue(res["release_attestation_self_reported"])

    def test_unity_only_without_godot_export_can_pass(self):
        self.manifest["targets"] = ["unity6"]
        self.manifest["engines"].pop("godot4")
        self.manifest["files"] = [self.manifest["files"][0]]
        self.assertTrue(self.evaluate()["release_ready"])

    def test_godot_only_without_unity_report_can_pass(self):
        self.manifest["targets"] = ["godot4"]
        self.manifest["engines"].pop("unity6")
        (self.root / "out/import.json").unlink()
        self.assertTrue(self.evaluate()["release_ready"])

    def test_missing_unity_report_blocks_only_unity(self):
        (self.root / "out/import.json").unlink()
        res = self.evaluate()
        self.assertTrue(res["technical_passed"])
        self.assertFalse(res["release_ready"])
        self.assertTrue(res["engine_ready"]["godot4"]["ready_attested"])
        self.assertFalse(res["engine_ready"]["unity6"]["ready_attested"])

    def test_sha_missing_or_mismatch_blocks(self):
        for invalid in (None, "", "0" * 64, "REPLACE"):
            with self.subTest(invalid=invalid):
                self.manifest["source_sha256"] = invalid
                res = self.evaluate()
                self.assertFalse(res["technical_passed"])
                self.assertFalse(res["release_ready"])

    def test_fake_unity_report_hash_blocks(self):
        self.report["source_sha256"] = "0" * 64
        self.flush_report()
        self.assertFalse(self.evaluate()["technical_passed"])

    def test_wrong_unity_importer_blocks(self):
        self.report["importer_type"] = "TextureImporter"
        self.flush_report()
        self.assertFalse(self.evaluate()["engine_ready"]["unity6"]["ready_attested"])

    def test_wrong_unity_version_blocks(self):
        self.report["editor_version"] = "6000.3.0f1"
        self.flush_report()
        self.assertFalse(self.evaluate()["release_ready"])

    def test_vulnerable_unity_patch_blocks(self):
        self.report["editor_version"] = "6000.6.5f1"
        self.flush_report()
        self.assertFalse(self.evaluate()["release_ready"])

    def test_no_animation_clip_blocks_character(self):
        self.report["animation_clip_count"] = 0
        self.flush_report()
        self.assertFalse(self.evaluate()["release_ready"])

    def test_missing_godot_tres_route_blocks(self):
        self.manifest["files"].pop()
        self.assertFalse(self.evaluate()["technical_passed"])

    def test_png_json_fallback_not_certified_by_aseprite_probe(self):
        self.manifest["engines"]["unity6"]["delivery_route"] = "png_json_fallback"
        res = self.evaluate()
        self.assertFalse(res["release_ready"])
        self.assertFalse(res["engine_ready"]["unity6"]["ready_attested"])

    def test_duplicate_target_and_unknown_target(self):
        self.manifest["targets"] = ["godot4", "godot4", "unity6", "unsupported"]
        self.assertFalse(self.evaluate()["technical_passed"])

    def test_missing_engine_proof_blocks(self):
        (self.root / "proof/unity.png").unlink()
        self.assertFalse(self.evaluate()["release_ready"])
        self.assertFalse(self.evaluate()["technical_passed"])

    def test_missing_art_proof_blocks(self):
        (self.root / "proof/art.png").unlink()
        self.assertFalse(self.evaluate()["release_ready"])
        self.assertFalse(self.evaluate()["technical_passed"])

    def test_art_blocker_prevents_release(self):
        self.manifest["review"]["blockers"] = ["Silhouette inconsistent"]
        self.assertTrue(self.evaluate()["technical_passed"])
        self.assertFalse(self.evaluate()["release_ready"])

    def test_unknown_engine_delivery_route_blocks(self):
        self.manifest["engines"]["godot4"]["delivery_route"] = "magical"
        self.assertFalse(self.evaluate()["technical_passed"])

    def test_malicious_path_cannot_escape_workspace(self):
        self.manifest["engines"]["godot4"]["evidence"] = ["../../etc/hosts"]
        self.assertFalse(self.evaluate()["technical_passed"])


class UnityStaticPreflightTests(unittest.TestCase):
    def setUp(self):
        self.work = tempfile.TemporaryDirectory()
        self.addCleanup(self.work.cleanup)
        self.root = Path(self.work.name)
        (self.root / "Assets").mkdir()
        (self.root / "Packages").mkdir()
        (self.root / "ProjectSettings").mkdir()
        (self.root / "Assets" / "Hero.aseprite").write_text("synthetic", encoding="utf8")
        self.create_project(editor="6000.6.8f1", with_importer=True, with_urp=True)

    def create_project(self, *, editor, with_importer, with_urp, with_tiles=False):
        (self.root / "ProjectSettings" / "ProjectVersion.txt").write_text(f"m_EditorVersion: {editor}\n", encoding="utf8")
        packages = {}
        if with_importer: packages["com.unity.2d.aseprite"] = "6.0.0"
        if with_urp: packages["com.unity.render-pipelines.universal"] = "17.0.0"
        if with_tiles: packages["com.unity.2d.tilemap.extras"] = "9.0.1"
        (self.root / "Packages" / "manifest.json").write_text(json.dumps({"dependencies": packages}), encoding="utf8")
        (self.root / "Packages" / "packages-lock.json").write_text(json.dumps({"dependencies": {k:{"version":v} for k,v in packages.items()}}), encoding="utf8")

    def test_current_project_static_preflight_only(self):
        res=unity.audit_project(self.root)
        self.assertTrue(res["technical_preflight_passed"])
        self.assertFalse(res["editor_runtime_tested"])
        self.assertIn("Assets/Hero.aseprite", res["aseprite_source_files"])

    def test_missing_importer_fails(self):
        self.create_project(editor="6000.6.8f1",with_importer=False,with_urp=True)
        self.assertFalse(unity.audit_project(self.root)["technical_preflight_passed"])

    def test_missing_urp_fails_when_required(self):
        self.create_project(editor="6000.6.8f1",with_importer=True,with_urp=False)
        self.assertFalse(unity.audit_project(self.root)["technical_preflight_passed"])
        self.assertTrue(unity.audit_project(self.root,require_urp=False)["technical_preflight_passed"])

    def test_tile_extras_fails_when_required(self):
        self.assertFalse(unity.audit_project(self.root,require_tiles=True)["technical_preflight_passed"])
        self.create_project(editor="6000.6.8f1",with_importer=True,with_urp=True,with_tiles=True)
        self.assertTrue(unity.audit_project(self.root,require_tiles=True)["technical_preflight_passed"])

    def test_earlier_unity_patch_raises(self):
        self.create_project(editor="6000.6.7f1",with_importer=True,with_urp=True)
        res=unity.audit_project(self.root)
        self.assertFalse(res["technical_preflight_passed"])
        self.assertIn("security", " ".join(res["errors"]))

    def test_not_a_runtime_test(self):
        self.assertFalse(unity.audit_project(self.root)["editor_runtime_tested"])


if __name__ == "__main__":
    unittest.main()
