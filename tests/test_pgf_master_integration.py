"""Pure tests for the unified PGF + MasterSkill + Malloy Master MCP integration."""

from __future__ import annotations

import asyncio
from pathlib import Path

import pytest

import aseprite_mcp.server  # noqa: F401
from aseprite_mcp.app import mcp
from aseprite_mcp.core import config
from aseprite_mcp.core.errors import ValidationFailed
from aseprite_mcp.core.pgf_bridge import (
    build_aseprite_from_frames,
    build_aseprite_from_world,
    build_framework,
)
from aseprite_mcp.tools.aseprite_native import (
    aseprite_manual_lookup,
    aseprite_run_command,
    aseprite_use_tool,
)
from aseprite_mcp.tools.master_skill import master_skill_get_guidance
from aseprite_mcp.tools.pgf_master import (
    pgf_generate_asset,
    pgf_generate_biome_pack,
    pgf_generate_character_views,
    pgf_generate_clip,
    pgf_generate_monster,
    pgf_generate_npc,
    pgf_generate_world,
    pgf_illuminate_asset,
    pgf_synthesize_sfx,
)
from pgf.domain.assets import AssetSpec, Family
from pgf.domain.world import WorldSpec, route

pytestmark = pytest.mark.pure


def test_master_mcp_registers_pgf_and_skill_tools() -> None:
    tools = asyncio.run(mcp.list_tools())
    names = {t.name for t in tools}
    expected = {
        "pgf_generate_asset",
        "pgf_generate_character_views",
        "pgf_generate_clip",
        "pgf_generate_world",
        "pgf_illuminate_asset",
        "pgf_synthesize_sfx",
        "pgf_generate_monster",
        "pgf_generate_npc",
        "pgf_generate_biome_pack",
        "master_skill_get_guidance",
        "master_skill_validate_manifest",
        "aseprite_manual_lookup",
        "aseprite_run_command",
        "aseprite_use_tool",
        "aseprite_cli_batch",
        "health_check",
        "create_sprite",
    }
    assert expected.issubset(names)
    assert len(names) == 191


def test_pgf_asset_and_lua_bridge_pure(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ASEPRITE_MCP_WORKSPACE", str(tmp_path))
    config.workspace.cache_clear() if hasattr(config.workspace, "cache_clear") else None

    res = pgf_generate_asset(
        output_prefix="hero",
        family="character",
        seed=73,
        materialize_aseprite=False,
    )
    assert res["status"] == "SEMANTIC_BASE_READY"
    assert res["qa"]["technical_pass"] is True
    assert Path(res["png_file"]).is_file()

    # Verify Lua bridge generates semantic layers from the PGF frame
    fw = build_framework(tmp_path / "hero.pgf")
    asset = fw.asset(AssetSpec(family=Family.CHARACTER, seed=73))
    lua_body, args = build_aseprite_from_frames([asset.frame], "hero.aseprite")
    assert "HEAD" in args["layers"]
    assert "TORSO" in args["layers"]
    assert len(args["palette"]) <= 32
    assert "Sprite(ARG.width, ARG.height, ColorMode.RGB)" in lua_body


def test_pgf_views_clip_light_and_sfx_pure(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ASEPRITE_MCP_WORKSPACE", str(tmp_path))

    views_res = pgf_generate_character_views(
        output_prefix="npc",
        seed=11,
        role="artisan",
        materialize_aseprite=False,
    )
    assert views_res["status"] == "SEMANTIC_BASE_READY"
    assert len(views_res["views"]) == 4

    clip_res = pgf_generate_clip(
        output_prefix="walker",
        family="character",
        motion="walk",
        seed=11,
        materialize_aseprite=False,
    )
    assert clip_res["status"] == "SEMANTIC_BASE_READY"
    assert clip_res["frame_count"] == 8

    lit_res = pgf_illuminate_asset(
        output_prefix="lantern",
        family="prop",
        seed=73,
        materialize_aseprite=False,
    )
    assert lit_res["status"] == "SEMANTIC_BASE_READY"

    sfx_res = pgf_synthesize_sfx(filename="step.wav", kind="step", seed=73)
    assert Path(sfx_res["file"]).is_file()
    assert sfx_res["bytes"] > 0


def test_pgf_world_and_lua_bridge_pure(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ASEPRITE_MCP_WORKSPACE", str(tmp_path))

    res = pgf_generate_world(
        output_dir="world_01",
        width_tiles=12,
        height_tiles=12,
        seed=73,
        route_start_x=6,
        route_start_y=0,
        route_goal_x=6,
        route_goal_y=11,
        materialize_aseprite=False,
    )
    assert res["status"] == "WORLD_COMPILED"
    assert len(res["route_cells"]) == 12
    assert Path(res["scene"]["terrain_png"]).is_file()

    fw = build_framework(tmp_path / "world_01" / "world.pgf")
    snap = fw.world(WorldSpec(12, 12, 73))
    surf = fw.map(snap)
    path_cells = route(snap.world, (6, 0), (6, 11))
    lua_body, args = build_aseprite_from_world(snap.world, surf, "world.aseprite", path_cells)
    assert args["width"] == 192
    assert args["height"] == 192
    assert "COLLISION_MASK" in lua_body
    assert "ROUTE_OVERLAY" in lua_body


def test_master_skill_guidance_and_traversal_block() -> None:
    res = master_skill_get_guidance("SKILL.md")
    assert "Aseprite" in res["content"]

    with pytest.raises(ValidationFailed):
        master_skill_get_guidance("../pyproject.toml")


def test_expanded_monsters_npcs_and_biome_pack(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("ASEPRITE_MCP_WORKSPACE", str(tmp_path))

    for arch in ("beast", "slime", "golem", "wraith"):
        m_res = pgf_generate_monster(
            output_prefix=f"mon_{arch}",
            archetype=arch,
            seed=5,
            materialize_aseprite=False,
        )
        assert m_res["status"] == "SEMANTIC_BASE_READY"

    for npc_arch in ("villager", "guard", "mage", "merchant"):
        n_res = pgf_generate_npc(
            output_prefix=f"npc_{npc_arch}",
            archetype=npc_arch,
            seed=9,
            materialize_aseprite=False,
        )
        assert n_res["status"] == "SEMANTIC_BASE_READY"

    pack = pgf_generate_biome_pack(
        output_dir="biome_volcanic",
        biome="volcanic",
        seed=42,
        npc_archetype="mage",
        monster_archetype="wraith",
        materialize_aseprite=False,
    )
    # The manifest needs a native .aseprite source; test_master_tools covers that path.
    assert pack["status"] == "SEMANTIC_BASE_READY"
    assert Path(pack["environment_png"]).is_file()
    assert Path(pack["npc"]["png_file"]).is_file()
    assert Path(pack["monster"]["frames"][0]["png_file"]).is_file()


def test_mcp_resources_and_prompts_registered() -> None:
    resources = asyncio.run(mcp.list_resources())
    prompts = asyncio.run(mcp.list_prompts())
    assert any(str(r.uri) == "skill://aseprite-master/SKILL.md" for r in resources)
    prompt_names = {p.name for p in prompts}
    assert {"p0_p8_production_workflow", "world_and_biome_workflow"}.issubset(prompt_names)


def test_aseprite_official_manual_and_headless_guards() -> None:
    idx = aseprite_manual_lookup("index")
    assert idx["total_docs"] >= 100
    assert "sprite" in idx["api_topics"]
    assert "ConvolutionMatrix" in idx["commands"]

    doc = aseprite_manual_lookup("command/ConvolutionMatrix")
    assert "ConvolutionMatrix" in doc["content"]

    with pytest.raises(ValidationFailed):
        aseprite_run_command("sprite.aseprite", "Timeline")

    with pytest.raises(ValidationFailed):
        aseprite_use_tool("sprite.aseprite", "gradient", [[0, 0]])

    with pytest.raises(ValidationFailed):
        aseprite_use_tool("sprite.aseprite", "pencil", [[0, 0]], ink="shading")
