"""MasterSkill guidance, resources and prompts, the bundled manual, and the tool catalog."""

from __future__ import annotations

import asyncio

import pytest

import aseprite_mcp.server  # noqa: F401
from aseprite_mcp.app import mcp
from aseprite_mcp.core.errors import ValidationFailed
from aseprite_mcp.tools.aseprite_native import aseprite_manual_lookup
from aseprite_mcp.tools.master_skill import master_skill_get_guidance

pytestmark = pytest.mark.pure


def test_the_server_registers_the_skill_sound_and_manual_tools() -> None:
    names = {t.name for t in asyncio.run(mcp.list_tools())}
    assert {
        "master_skill_get_guidance",
        "master_skill_validate_manifest",
        "aseprite_manual_lookup",
        "pgf_synthesize_sfx",
        "health_check",
        "create_sprite",
    } <= names
    assert len(names) == 166


def test_master_skill_guidance_and_traversal_block() -> None:
    res = master_skill_get_guidance("SKILL.md")
    assert "Aseprite" in res["content"]

    with pytest.raises(ValidationFailed):
        master_skill_get_guidance("../pyproject.toml")


def test_mcp_resources_and_prompts_registered() -> None:
    resources = asyncio.run(mcp.list_resources())
    prompts = asyncio.run(mcp.list_prompts())
    assert any(str(r.uri) == "skill://aseprite-master/SKILL.md" for r in resources)
    prompt_names = {p.name for p in prompts}
    assert {"p0_p8_production_workflow", "world_and_biome_workflow"}.issubset(prompt_names)


def test_aseprite_official_manual() -> None:
    idx = aseprite_manual_lookup("index")
    assert idx["total_docs"] >= 100
    assert "sprite" in idx["api_topics"]
    assert "ConvolutionMatrix" in idx["commands"]

    doc = aseprite_manual_lookup("command/ConvolutionMatrix")
    assert "ConvolutionMatrix" in doc["content"]
