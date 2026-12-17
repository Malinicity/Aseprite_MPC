"""Regressions for the native-command, CLI-batch, PGF and MasterSkill tools.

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


# ----------------------------------------------------------- aseprite_run_command
@pytest.mark.pure
@pytest.mark.parametrize("command", [
    "RunScript", "SaveFileCopyAs", "SaveFileAs", "SaveFile", "OpenFile", "OpenBrowser",
    "OpenInFolder", "Launch", "ExportSpriteSheet", "ExportTileset", "ImportSpriteSheet",
    "LoadPalette", "SavePalette", "LoadMask", "SaveMask", "Options", "SomeFutureCommand",
])
def test_run_command_refuses_anything_that_is_not_an_allowlisted_edit(ws, command):
    refused("aseprite_run_command", "not allowed", filename="s.aseprite", command=command)


@pytest.mark.pure
@pytest.mark.parametrize("key", ["filename", "fileName", "textureFilename", "path"])
def test_run_command_refuses_file_parameters(ws, key):
    refused("aseprite_run_command", "file path", filename="s.aseprite",
            command="InvertColor", params={key: "../outside/x.png"})


@pytest.mark.parametrize("command,params", [
    ("InvertColor", {}),
    ("Flip", {"orientation": "horizontal"}),
    ("BrightnessContrast", {"brightness": 10, "contrast": 5}),
    ("CanvasSize", {"right": 4}),
])
def test_run_command_still_runs_document_edits(ws, command, params):
    make_sprite(ws / "s.aseprite")
    out = call("aseprite_run_command", filename="s.aseprite", command=command, params=params)
    assert out["command"] == command


# -------------------------------------------------------------- aseprite_use_tool
@pytest.mark.parametrize("tool", [
    "pencil", "line", "rectangle", "filled_rectangle", "ellipse", "filled_ellipse",
    "paint_bucket", "eraser", "contour", "polygon", "spray", "blur", "jumble",
])
def test_use_tool_runs_every_advertised_tool(ws, tool):
    make_sprite(ws / "s.aseprite")
    out = call("aseprite_use_tool", filename="s.aseprite", tool=tool,
               points=[[2, 2], [9, 9], [2, 12]], color="#00ff00")
    assert out["tool"] == tool


@pytest.mark.parametrize("ink", [
    "default", "alpha_compositing", "copy_color", "lock_alpha", "simple",
])
def test_use_tool_paints_with_every_advertised_ink(ws, ink):
    make_sprite(ws / "s.aseprite")
    call("aseprite_use_tool", filename="s.aseprite", tool="pencil",
         points=[[3, 4]], color="#0000ff", ink=ink)
    out = run_lua(
        """
        local spr = open_sprite(ARG.src)
        local cel = spr.layers[1]:cel(1)
        local px = cel.image:getPixel(3 - cel.position.x, 4 - cel.position.y)
        RESULT = { b = app.pixelColor.rgbaB(px), r = app.pixelColor.rgbaR(px) }
        """,
        {"src": (ws / "s.aseprite").as_posix()},
    )
    assert (out["r"], out["b"]) == (0, 255)


@pytest.mark.pure
@pytest.mark.parametrize("points", [[[1]], [[1, 2, 3]]])
def test_use_tool_refuses_malformed_points(ws, points):
    refused("aseprite_use_tool", r"\[x, y\]", filename="s.aseprite", tool="pencil", points=points)


# ------------------------------------------------------------- aseprite_cli_batch
def test_cli_batch_refuses_a_layer_name_that_leaves_the_workspace(ws):
    (ws / "out").mkdir()
    make_sprite(ws / "bad.aseprite", layers=("../../outside/pwn", "ok"))
    refused("aseprite_cli_batch", "path separator", filename="bad.aseprite",
            output_pattern="out/{layer}.png", split_layers=True)
    assert list((ws.parent / "outside").iterdir()) == []


def test_cli_batch_refuses_a_tag_name_that_leaves_the_workspace(ws):
    (ws / "out").mkdir()
    make_sprite(ws / "bad.aseprite", tags=("../../outside/pwn",))
    refused("aseprite_cli_batch", "path separator", filename="bad.aseprite",
            output_pattern="out/{tag}.png", split_tags=True)
    assert list((ws.parent / "outside").iterdir()) == []


def test_cli_batch_pattern_does_not_clobber(ws):
    make_sprite(ws / "s.aseprite", layers=("body",))
    victim = ws / "out" / "body.png"
    victim.parent.mkdir()
    victim.write_bytes(b"precious")
    refused("aseprite_cli_batch", "overwrite", filename="s.aseprite",
            output_pattern="out/{layer}.png", split_layers=True)
    assert victim.read_bytes() == b"precious"


@pytest.mark.pure
def test_cli_batch_split_needs_its_placeholder(ws):
    (ws / "s.aseprite").write_bytes(b"not opened")
    refused("aseprite_cli_batch", "layer", filename="s.aseprite",
            output_pattern="out.png", split_layers=True)
    refused("aseprite_cli_batch", "tag", filename="s.aseprite",
            output_pattern="out.png", split_tags=True)


@pytest.mark.pure
@pytest.mark.parametrize("pattern", ["{fullname}", "{path}/x.png"])
def test_cli_batch_refuses_placeholders_that_choose_the_directory(ws, pattern):
    (ws / "s.aseprite").write_bytes(b"not opened")
    refused("aseprite_cli_batch", "placeholder", filename="s.aseprite",
            output_pattern=pattern, overwrite=True)


def test_cli_batch_exports_layers(ws):
    make_sprite(ws / "two.aseprite", layers=("body", "hat"))
    call("aseprite_cli_batch", filename="two.aseprite",
         output_pattern="out/{layer}.png", split_layers=True)
    assert sorted(p.name for p in (ws / "out").iterdir()) == ["body.png", "hat.png"]


@pytest.mark.pure
@pytest.mark.parametrize("extra", [
    {"trim": True}, {"sheet": "sheet.png"}, {"data": "sheet.json"},
], ids=["trim", "sheet", "data"])
def test_cli_batch_keeps_cli_only_options_away_from_patterns(ws, extra):
    (ws / "s.aseprite").write_bytes(b"not opened")
    refused("aseprite_cli_batch", "cannot be combined", filename="s.aseprite",
            output_pattern="out/{layer}.png", split_layers=True, **extra)


def test_cli_batch_writes_a_sheet_with_its_data(ws):
    make_sprite(ws / "s.aseprite")
    call("aseprite_cli_batch", filename="s.aseprite", output_pattern="out/flat.png",
         sheet="out/sheet.png", data="out/sheet.json", trim=True)
    assert (ws / "out" / "sheet.png").is_file()
    assert (ws / "out" / "sheet.json").is_file()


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
    refused("pgf_generate_asset", "already exists", output_prefix="hero")


@pytest.mark.pure
def test_missing_manifest_is_named_to_the_client(ws):
    refused("master_skill_validate_manifest", "nope.json", manifest_path="nope.json")


@pytest.mark.pure
def test_missing_manual_topic_is_named_to_the_client(ws):
    refused("aseprite_manual_lookup", "no-such-topic", topic="no-such-topic")


@pytest.mark.pure
def test_missing_source_sprite_is_named_to_the_client(ws):
    refused("aseprite_cli_batch", "ghost.aseprite", filename="ghost.aseprite",
            output_pattern="out.png")


# ------------------------------------ a refused PGF call writes nothing at all
@pytest.mark.pure
@pytest.mark.parametrize("tool,existing,args", [
    ("pgf_generate_asset", "h.aseprite", {"output_prefix": "h"}),
    ("pgf_generate_npc", "h.aseprite", {"output_prefix": "h"}),
    ("pgf_generate_monster", "h.aseprite", {"output_prefix": "h"}),
    ("pgf_illuminate_asset", "h.aseprite", {"output_prefix": "h"}),
    ("pgf_generate_clip", "h_walk_08.png", {"output_prefix": "h"}),
    ("pgf_generate_monster", "h_walk_08.png", {"output_prefix": "h", "motion": "walk"}),
    ("pgf_generate_character_views", "h_back.png", {"output_prefix": "h"}),
    ("pgf_generate_world", "world.pgf", {"output_dir": "."}),
    ("pgf_generate_world", "world.aseprite", {"output_dir": "."}),
    ("pgf_generate_biome_pack", "asset_manifest.json", {"output_dir": "."}),
])
def test_pgf_refusal_leaves_no_partial_output(ws, tool, existing, args):
    if args.get("output_dir") == ".":
        args = {"output_dir": "pack"}
        (ws / "pack").mkdir()
        target = ws / "pack" / existing
    else:
        target = ws / existing
    target.write_bytes(b"precious")
    before = sorted(p.relative_to(ws) for p in ws.rglob("*"))

    refused(tool, "already exists", **args)

    assert sorted(p.relative_to(ws) for p in ws.rglob("*")) == before
    assert target.read_bytes() == b"precious"


@pytest.mark.pure
def test_pgf_prefix_keeps_a_dot_that_is_not_an_extension(ws):
    out = call("pgf_generate_asset", output_prefix="hero.v2", materialize_aseprite=False)
    assert Path(out["png_file"]).name == "hero.v2.png"


@pytest.mark.pure
def test_pgf_world_refuses_half_a_route(ws):
    refused("pgf_generate_world", "route", output_dir="w", route_start_x=1,
            materialize_aseprite=False)


# ------------------------------------------------------------------- biome pack
@pytest.mark.pure
def test_biome_pack_without_a_native_source_does_not_claim_validation(ws):
    out = call("pgf_generate_biome_pack", output_dir="bp", materialize_aseprite=False)
    assert out["status"] == "SEMANTIC_BASE_READY"
    assert out["manifest_path"] is None


def test_biome_pack_passes_the_validator_it_runs(ws):
    out = call("pgf_generate_biome_pack", output_dir="bp")
    assert out["manifest_validation"]["report"]["errors"] == []
    assert out["status"] == "BIOME_PACK_READY"


# -------------------------------------------------------------------- packaging
@pytest.mark.pure
def test_wheel_ships_the_master_skill_data():
    root = Path(__file__).resolve().parents[1]
    # Read as text: tomllib is 3.11+, and 3.10 is in the CI matrix.
    project = (root / "pyproject.toml").read_text(encoding="utf-8")
    assert '[tool.hatch.build.targets.wheel.force-include]' in project
    assert '"master_skill" = "aseprite_mcp/_master_skill"' in project
