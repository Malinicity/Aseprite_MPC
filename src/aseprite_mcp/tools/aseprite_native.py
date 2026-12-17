"""Direct official Aseprite Lua API, app.command.*, app.useTool, CLI batch, and manual lookup."""

from __future__ import annotations

import re
from typing import Any

from ..app import mcp
from ..core import exportplan
from ..core.errors import ExportError, ValidationFailed, WorkspaceError
from ..core.models import FRAME_GUARD_LUA, FrameRef
from ..core.paths import ensure_output_path
from ..core.runner import run_cli, run_lua
from ..core.skill_data import skill_root
from .common import lua_path, parse_color, resolve_path
from .export import _export_pattern, _require_scale

# An allowlist, and it has to be one. `app.command` also holds RunScript (arbitrary Lua,
# with `io` and `os`), Launch, OpenBrowser, and a dozen commands that read or write whatever
# path they are handed, none of it passing through the workspace sandbox. A blocklist is
# wrong by default for every command nobody thought of, and for every one a future Aseprite
# adds. These edit the open document and take no path.
_ALLOWED_COMMANDS = frozenset({
    "AutocropSprite",
    "BrightnessContrast",
    "CanvasSize",
    "CelOpacity",
    "ChangePixelFormat",
    "ColorCurve",
    "ColorQuantization",
    "ConvolutionMatrix",
    "CropSprite",
    "Despeckle",
    "DuplicateLayer",
    "FlattenLayers",
    "Flip",
    "HueSaturation",
    "InvertColor",
    "LayerOpacity",
    "MergeDownLayer",
    "NewFrame",
    "NewLayer",
    "Outline",
    "RemoveFrame",
    "RemoveLayer",
    "ReplaceColor",
    "ReverseFrames",
    "SpriteSize",
})

_PATH_PARAM_RE = re.compile(r"file|path|folder", re.IGNORECASE)

_SAFE_TOOLS = frozenset({
    "blur",
    "contour",
    "ellipse",
    "eraser",
    "filled_ellipse",
    "filled_rectangle",
    "jumble",
    "line",
    "paint_bucket",
    "pencil",
    "polygon",
    "rectangle",
    "spray",
})

_SAFE_INKS = frozenset({
    "default",
    "alpha_compositing",
    "copy_color",
    "lock_alpha",
    "simple",
})

_BRUSH_TYPES = frozenset({"circle", "square", "line"})
_MAX_BRUSH_SIZE = 64  # Aseprite's own ceiling

_SHEET_TYPES = frozenset({"horizontal", "vertical", "rows", "columns", "packed"})


@mcp.tool()
def aseprite_manual_lookup(topic: str = "index") -> dict[str, Any]:
    """Query the official Aseprite Lua API & command manual bundled in this server.

    Use topic='index' to list all API topics and app.command.* references, or pass a
    topic such as 'sprite', 'layer', 'cel', 'tag', 'slice', 'tileset', 'palette',
    'image', 'ink', 'tool', or 'command/ConvolutionMatrix'.
    """
    root = (skill_root() / "references" / "aseprite_api" / "api").resolve()
    if not root.is_dir():
        raise WorkspaceError(f"Official Aseprite API manual directory not found: {root}")

    clean = topic.strip().lstrip("/").removesuffix(".md")
    if clean in ("", "index"):
        top_topics = sorted(p.stem for p in root.glob("*.md"))
        cmd_dir = root / "command"
        commands = sorted(p.stem for p in cmd_dir.glob("*.md")) if cmd_dir.is_dir() else []
        return {
            "topic": "index",
            "api_topics": top_topics,
            "commands": commands,
            "total_docs": len(top_topics) + len(commands),
        }

    if ":" in clean or "\x00" in clean or clean.startswith("\\"):
        raise ValidationFailed(f"Invalid manual topic: {topic!r}")

    candidate = (root / f"{clean}.md").resolve()
    if not candidate.is_relative_to(root):
        raise ValidationFailed(f"Topic escapes manual root: {topic!r}")
    if not candidate.is_file():
        # Case-insensitive fallback search across api/ and api/command/
        matches = [
            p for p in root.rglob("*.md")
            if p.stem.lower() == clean.lower() or f"command/{p.stem}".lower() == clean.lower()
        ]
        if not matches:
            raise ValidationFailed(
                f"Aseprite manual topic not found: {topic!r}. Use topic='index' to list them."
            )
        candidate = matches[0]

    return {
        "topic": str(candidate.relative_to(root)).replace("\\", "/").removesuffix(".md"),
        "content": candidate.read_text(encoding="utf-8"),
    }


@mcp.tool()
def aseprite_run_command(
    filename: str,
    command: str,
    params: dict[str, Any] | None = None,
    layer: str | None = None,
    frame: int | None = None,
) -> dict[str, Any]:
    """Execute an allowlisted `app.command.<Command>` on a sprite in the workspace, then save it.

    Allowed (document edits only): AutocropSprite, BrightnessContrast, CanvasSize, CelOpacity,
    ChangePixelFormat, ColorCurve, ColorQuantization, ConvolutionMatrix, CropSprite, Despeckle,
    DuplicateLayer, FlattenLayers, Flip, HueSaturation, InvertColor, LayerOpacity,
    MergeDownLayer, NewFrame, NewLayer, Outline, RemoveFrame, RemoveLayer, ReplaceColor,
    ReverseFrames, SpriteSize.

    Every other command is refused, including scripts, open/save/export and anything that
    takes a file path: those would act outside the workspace sandbox. `ui = false` is forced.
    """
    cmd = command.strip()
    if cmd not in _ALLOWED_COMMANDS:
        raise ValidationFailed(
            f"app.command.{cmd} is not allowed here. Allowed: {sorted(_ALLOWED_COMMANDS)}. "
            "For opening, saving or exporting files use the dedicated sprite and export tools."
        )

    cmd_params = dict(params or {})
    path_keys = sorted(k for k in cmd_params if _PATH_PARAM_RE.search(k))
    if path_keys:
        raise ValidationFailed(
            f"params {path_keys} look like a file path, which this tool does not pass on."
        )
    cmd_params["ui"] = False
    frame_num = FrameRef.arg("frame", frame) if frame is not None else None

    args = {
        "src": lua_path(resolve_path(filename)),
        "cmd": cmd,
        "params": cmd_params,
        "layer": layer,
        "frame": frame_num,
    }
    body = FRAME_GUARD_LUA + """
    local spr = open_sprite(ARG.src)
    app.activeSprite = spr
    if ARG.layer ~= nil then
      app.activeLayer = find_layer(spr, ARG.layer)
    end
    if ARG.frame ~= nil then
      local framenum = require_frame(spr, ARG.frame, "frame")
      app.activeFrame = spr.frames[framenum]
    end
    local fn = app.command[ARG.cmd]
    if fn == nil then
      error("Unknown app.command: " .. tostring(ARG.cmd), 0)
    end
    fn(ARG.params)
    save_sprite(spr)
    RESULT = {
      file = ARG.src,
      command = ARG.cmd,
      width = spr.width,
      height = spr.height,
      frames = #spr.frames,
    }
    """
    return run_lua(body, args)


@mcp.tool()
def aseprite_use_tool(
    filename: str,
    tool: str,
    points: list[list[int]],
    color: str = "white",
    brush_size: int = 1,
    brush_type: str = "circle",
    ink: str = "default",
    layer: str | None = None,
    frame: int = 1,
) -> dict[str, Any]:
    """Paint using Aseprite's native `app.useTool` (pencil, paint_bucket, contour, etc.).

    `points` is a list of [x, y]. `layer` defaults to the top layer. Blocks the `gradient`
    tool and `shading` ink, which crash headless Aseprite (`-b`).
    """
    t = tool.strip().lower()
    if t not in _SAFE_TOOLS:
        raise ValidationFailed(
            f"Unsupported or unsafe headless tool {tool!r}. Allowed: {sorted(_SAFE_TOOLS)}."
        )
    ik = ink.strip().lower()
    if ik not in _SAFE_INKS:
        raise ValidationFailed(
            f"Unsupported or unsafe headless ink {ink!r}. Allowed: {sorted(_SAFE_INKS)}."
        )
    btype = brush_type.strip().lower()
    if btype not in _BRUSH_TYPES:
        raise ValidationFailed(
            f"Unknown brush_type {brush_type!r}. Allowed: {sorted(_BRUSH_TYPES)}."
        )
    if not 1 <= brush_size <= _MAX_BRUSH_SIZE:
        raise ValidationFailed(f"brush_size must be 1-{_MAX_BRUSH_SIZE} (got {brush_size}).")
    if not points:
        raise ValidationFailed("points must contain at least one [x, y] coordinate.")
    for point in points:
        if len(point) != 2:
            raise ValidationFailed(f"Each point must be an [x, y] pair (got {point}).")

    args = {
        "src": lua_path(resolve_path(filename)),
        "tool": t,
        "points": [[int(x), int(y)] for x, y in points],
        "color": parse_color(color),
        "brush_size": brush_size,
        "brush_type": btype,
        "ink": ik,
        "layer": layer,
        "frame": FrameRef.arg("frame", frame),
    }
    body = FRAME_GUARD_LUA + """
    local spr = open_sprite(ARG.src)
    local lyr = find_layer(spr, ARG.layer)
    local framenum = require_frame(spr, ARG.frame, "frame")
    local cel = lyr:cel(framenum)
    if cel == nil then
      spr:newCel(lyr, framenum, Image(spr.width, spr.height, spr.colorMode), Point(0, 0))
    end
    local pts = {}
    for _, p in ipairs(ARG.points) do
      table.insert(pts, Point(p[1], p[2]))
    end
    local btype = BrushType.CIRCLE
    if ARG.brush_type == "square" then btype = BrushType.SQUARE
    elseif ARG.brush_type == "line" then btype = BrushType.LINE end

    local ink_val = Ink.SIMPLE
    if ARG.ink == "alpha_compositing" then ink_val = Ink.ALPHA_COMPOSITING
    elseif ARG.ink == "copy_color" then ink_val = Ink.COPY_COLOR
    elseif ARG.ink == "lock_alpha" then ink_val = Ink.LOCK_ALPHA end

    local paint
    if ARG.color.index ~= nil then
      paint = Color{ index = ARG.color.index }
    else
      paint = mkcolor(ARG.color)
    end

    app.useTool{
      tool = ARG.tool,
      color = paint,
      brush = Brush{ type = btype, size = ARG.brush_size },
      points = pts,
      cel = lyr:cel(framenum),
      layer = lyr,
      frame = spr.frames[framenum],
      ink = ink_val,
    }
    save_sprite(spr)
    RESULT = {
      file = ARG.src,
      tool = ARG.tool,
      points_count = #pts,
      layer = lyr.name,
      frame = framenum,
    }
    """
    return run_lua(body, args)


@mcp.tool()
def aseprite_cli_batch(
    filename: str,
    output_pattern: str,
    split_layers: bool = False,
    split_tags: bool = False,
    scale: int = 1,
    trim: bool = False,
    sheet: str | None = None,
    data: str | None = None,
    sheet_type: str = "packed",
    list_slices: bool = False,
    overwrite: bool = False,
) -> dict[str, Any]:
    """Run Aseprite's batch exporter (--split-layers, --split-tags, --scale, --trim, --sheet).

    output_pattern takes one of two shapes. With placeholders ("layers/{layer}.png",
    "anim/{tag}_{frame}.png") it writes one file per layer, tag or frame: the server expands
    the names itself, by the same rules as export_layers, export_tags and export_frames, and
    returns them in "files". `split_layers` needs `{layer}` and `split_tags` needs `{tag}`.
    A plain filename ("out.png", "walk.gif") goes to Aseprite's CLI, and only this shape
    takes `trim`, `sheet` and `data`.

    Existing files are not replaced unless overwrite=True.
    """
    src = resolve_path(filename)
    if not src.is_file():
        raise WorkspaceError(f"Source sprite not found: {filename}")

    is_pattern = "{" in output_pattern or "}" in output_pattern
    placeholders = set(exportplan.words(output_pattern.replace("\\", "/"))) if is_pattern else set()
    if split_layers and "layer" not in placeholders:
        raise ValidationFailed('split_layers needs "{layer}" in output_pattern.')
    if split_tags and "tag" not in placeholders:
        raise ValidationFailed('split_tags needs "{tag}" in output_pattern.')
    if sheet_type not in _SHEET_TYPES:
        raise ValidationFailed(
            f"Unknown sheet_type {sheet_type!r}. Allowed: {sorted(_SHEET_TYPES)}."
        )
    for label, value in (("sheet", sheet), ("data", data)):
        if value is not None and ("{" in value or "}" in value):
            raise ValidationFailed(f"{label} takes a plain filename, without placeholders.")

    if is_pattern:
        extras = [name for name, asked in
                  (("trim", trim), ("sheet", sheet is not None), ("data", data is not None))
                  if asked]
        if extras:
            raise ValidationFailed(
                f"{', '.join(extras)} cannot be combined with placeholders in output_pattern. "
                "Give a plain output filename, or use export_spritesheet for a sheet."
            )
        done = _export_pattern(filename, output_pattern, scale, overwrite,
                               split_layers=split_layers, split_tags=split_tags)
        return {
            "source": str(src),
            "output_pattern": output_pattern,
            "files": done["files"],
            "sheet": None,
            "data": None,
            "split_layers": split_layers,
            "split_tags": split_tags,
            "scale": done["scale"],
        }

    scale_value = _require_scale(scale, src, every_frame=sheet is not None)

    out_path = ensure_output_path(output_pattern, overwrite=overwrite, error_type=ExportError)
    if not overwrite:
        # Saving an animation as out.png makes Aseprite write out1.png, out2.png, ...
        numbered = re.compile(re.escape(out_path.stem) + r"\d+" + re.escape(out_path.suffix))
        taken = sorted(p.name for p in out_path.parent.iterdir() if numbered.fullmatch(p.name))
        if taken:
            raise ExportError(
                f"Output '{out_path}' would expand onto existing files: {', '.join(taken[:5])}. "
                "Pass overwrite=True to replace them."
            )

    sheet_path = (
        ensure_output_path(sheet, overwrite=overwrite, error_type=ExportError)
        if sheet is not None else None
    )
    data_path = (
        ensure_output_path(data, overwrite=overwrite, error_type=ExportError)
        if data is not None else None
    )

    cli_args: list[str] = [str(src)]
    if scale_value > 1:
        cli_args.extend(["--scale", str(scale_value)])
    if trim:
        cli_args.append("--trim")
    if sheet_path is not None:
        cli_args.extend(["--sheet", str(sheet_path), "--sheet-type", sheet_type])
    if data_path is not None:
        cli_args.extend(["--data", str(data_path), "--format", "json-array"])
        if list_slices:
            cli_args.append("--list-slices")

    cli_args.extend(["--save-as", str(out_path)])
    run_cli(cli_args)

    return {
        "source": str(src),
        "output_pattern": str(out_path),
        "sheet": str(sheet_path) if sheet_path is not None else None,
        "data": str(data_path) if data_path is not None else None,
        "split_layers": split_layers,
        "split_tags": split_tags,
        "scale": scale_value,
    }
