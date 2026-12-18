"""Integration tests for the high-level workflow tools.

Asserts the shared workflow_manifest.v1 contract. Requires Aseprite: runs only
under `pytest --run-aseprite`.
"""

import os

from aseprite_mcp.tools import workflow

_REQUIRED = {"ok", "schema_version", "kind", "created_files", "suggested_next_actions", "warnings"}


def _assert_manifest(m, kind):
    assert set(m) >= _REQUIRED
    assert m["ok"] is True
    assert m["schema_version"] == "workflow_manifest.v1"
    assert m["kind"] == kind
    assert isinstance(m["created_files"], list)
    assert isinstance(m["suggested_next_actions"], list) and m["suggested_next_actions"]
    assert m["warnings"] == []
    # every created-file entry has a consistent shape
    for entry in m["created_files"]:
        assert {"role", "path", "format"} <= set(entry)


def test_export_game_asset_bundle(idle_sprite):
    idle_sprite("w/bundle")
    m = workflow.export_game_asset_bundle("w/bundle.aseprite", scale=2)
    _assert_manifest(m, "game_asset_bundle")
    assert m["sprite"]["frames"] == 4

    roles = {e["role"] for e in m["exports"]}
    assert {"png", "gif", "spritesheet", "tag_gif"} <= roles
    # the spritesheet export carries its metadata path
    sheet = next(e for e in m["exports"] if e["role"] == "spritesheet")
    assert "metadata_path" in sheet and os.path.getsize(sheet["metadata_path"]) > 0
    # every advertised file exists on disk
    for e in m["exports"]:
        assert os.path.getsize(e["path"]) > 0
    for f in m["created_files"]:
        assert os.path.getsize(f["path"]) > 0  # manifest.json


def test_validate_sprite_for_game_export(idle_sprite):
    idle_sprite("w/val", 32)

    ok = workflow.validate_sprite_for_game_export(
        "w/val.aseprite",
        expected_width=32, expected_height=32,
        allowed_color_modes=["rgb"],
        min_frames=4, required_tags=["idle"],
    )
    _assert_manifest(ok, "validation")
    assert ok["validation"]["passed"] is True
    assert ok["validation"]["errors"] == []

    bad = workflow.validate_sprite_for_game_export(
        "w/val.aseprite", expected_width=64, required_tags=["walk"]
    )
    assert bad["validation"]["passed"] is False
    assert len(bad["validation"]["errors"]) >= 2  # wrong width + missing tag

    missing = workflow.validate_sprite_for_game_export("w/does_not_exist.aseprite")
    assert missing["validation"]["passed"] is False
    assert any("no such file" in e for e in missing["validation"]["errors"])
