"""Regressions for pattern exports and for refusals that must reach the client.

Everything goes through `mcp.call_tool`, because several of these defects were only
visible there: a refusal raised as a builtin `FileExistsError` looks fine when the
function is called directly and reaches a client as "Error executing tool" with the
message withheld.
"""

from __future__ import annotations

import asyncio
from pathlib import Path

import pytest
from mcp.server.mcpserver.exceptions import ToolError

import aseprite_mcp.server  # noqa: F401
from aseprite_mcp.app import mcp
from aseprite_mcp.core.runner import run_lua


@pytest.fixture
def ws(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A sandboxed workspace with a sibling directory nothing should be able to reach."""
    root = tmp_path / "ws"
    root.mkdir()
    (tmp_path / "outside").mkdir()
    monkeypatch.setenv("ASEPRITE_MCP_WORKSPACE", str(root))
    monkeypatch.delenv("ASEPRITE_MCP_ALLOW_ABSOLUTE", raising=False)
    return root


def call(name: str, **args):
    return asyncio.run(mcp.call_tool(name, args)).structured_content


def refused(name: str, match: str, **args) -> None:
    with pytest.raises(ToolError, match=match):
        call(name, **args)


def make_sprite(path: Path, layers=("art",), tags=()) -> None:
    run_lua(
        """
        local spr = Sprite(16, 16)
        spr.layers[1].name = ARG.layers[1]
        for i = 2, #ARG.layers do local l = spr:newLayer(); l.name = ARG.layers[i] end
        for _, l in ipairs(spr.layers) do
          local img = Image(16, 16)
          img:clear(app.pixelColor.rgba(255, 0, 0, 255))
          spr:newCel(l, 1, img, Point(0, 0))
        end
        for _, name in ipairs(ARG.tags) do spr:newTag(1, 1).name = name end
        spr:saveAs(ARG.p)
        RESULT = { ok = true }
        """,
        {"p": path.as_posix(), "layers": list(layers), "tags": list(tags)},
    )


# -------------------------------------------------------- pattern exports
@pytest.mark.parametrize("tool,pattern", [
    ("export_layers", "out/{layer}.png"),
    ("export_tags", "out/{tag}.png"),
    ("export_frames", "out/{tag}_{frame}.png"),
])
def test_pattern_exports_refuse_a_stored_name_that_leaves_the_workspace(ws, tool, pattern):
    (ws / "out").mkdir()
    make_sprite(ws / "bad.aseprite", layers=("../../outside/pwn",), tags=("../../outside/pwn",))
    refused(tool, "path separator", filename="bad.aseprite", output_pattern=pattern)
    assert list((ws.parent / "outside").iterdir()) == []


# ------------------------------------------- refusals have to reach the client
@pytest.mark.pure
def test_existing_output_is_named_to_the_client(ws):
    (ws / "hero.png").write_bytes(b"x")
    refused("pgf_synthesize_sfx", "already exists", filename="hero.png")


@pytest.mark.pure
def test_missing_manifest_is_named_to_the_client(ws):
    refused("master_skill_validate_manifest", "nope.json", manifest_path="nope.json")


@pytest.mark.pure
def test_missing_manual_topic_is_named_to_the_client(ws):
    refused("aseprite_manual_lookup", "no-such-topic", topic="no-such-topic")


# -------------------------------------------------------------------- packaging
@pytest.mark.pure
def test_wheel_ships_the_master_skill_data():
    root = Path(__file__).resolve().parents[1]
    # Read as text: tomllib is 3.11+, and 3.10 is in the CI matrix.
    project = (root / "pyproject.toml").read_text(encoding="utf-8")
    assert '[tool.hatch.build.targets.wheel.force-include]' in project
    assert '"master_skill" = "aseprite_mcp/_master_skill"' in project
