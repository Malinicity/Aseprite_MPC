"""Bridge between PGF Master Lab's semantic integer-grid engine and Aseprite Lua."""

from __future__ import annotations

import wave
from pathlib import Path
from typing import Any

from PIL import Image

from art_library.asset_art import AssetLibrary
from art_library.tile_art import TileLibrary
from pgf.adapters.native2d.assets import NativeAssets, NativeScene
from pgf.adapters.native2d.tiles import NativeTiles
from pgf.adapters.world_store import BoundWorldStore, FileFrameStore
from pgf.application.assets import Produce
from pgf.application.sdk import Framework
from pgf.application.world import CompileWorld
from pgf.domain.asset_review import assess_asset
from pgf.domain.assets import (
    AssetSpec,
    Family,
    NativeAsset,
    Placement,
    Scene,
    Surface,
)
from pgf.domain.audio import Sound, SoundSpec, synthesize
from pgf.domain.lighting import Light, illuminate
from pgf.domain.model import Color, Design, Expression, Frame, Hair, Role
from pgf.domain.semantics import Region
from pgf.domain.world import Terrain, World, WorldSpec


def build_framework(snapshot_path: Path) -> Framework:
    """Compose the PGF Framework facade over native adapters."""
    return Framework(
        Produce(AssetLibrary(), NativeAssets()),
        CompileWorld(TileLibrary(), NativeTiles()),
        BoundWorldStore(snapshot_path),
        FileFrameStore(snapshot_path.with_suffix(".frames")),
    )


def parse_design(
    role: str = "scout",
    hair_style: str = "swept",
    expression: str = "neutral",
    heads: float = 3.55,
    shoulder: float = 0.285,
    skin: str = "#d39770",
    hair: str = "#65403f",
    cloth: str = "#3e7775",
    trousers: str = "#494558",
    leather: str = "#86573d",
    accent: str = "#d4a265",
) -> Design:
    """Build a typed PGF Design from primitive tool arguments."""
    return Design(
        role=Role(role.lower()),
        hair_style=Hair(hair_style.lower()),
        expression=Expression(expression.lower()),
        heads=float(heads),
        shoulder=float(shoulder),
        skin=Color(skin),
        hair=Color(hair),
        cloth=Color(cloth),
        trousers=Color(trousers),
        leather=Color(leather),
        accent=Color(accent),
    )


def _rgba_palette_and_spans(
    width: int,
    height: int,
    rgba: bytes,
    layer_ids: bytes | None = None,
) -> tuple[list[tuple[int, int, int]], dict[int, list[list[int]]]]:
    """Extract unique RGB palette and horizontal RLE spans `[x, y, count, pal_idx]` per layer."""
    palette_map: dict[tuple[int, int, int], int] = {}
    palette: list[tuple[int, int, int]] = []
    spans_by_layer: dict[int, list[list[int]]] = {}

    for y in range(height):
        cur_layer = -1
        cur_pal = -1
        run_x = 0
        run_len = 0

        for x in range(width):
            idx = y * width + x
            off = idx * 4
            a = rgba[off + 3]
            if a == 0:
                if run_len > 0 and cur_layer >= 0:
                    spans_by_layer.setdefault(cur_layer, []).append([run_x, y, run_len, cur_pal])
                cur_layer = -1
                cur_pal = -1
                run_len = 0
                continue
            rgb = (rgba[off], rgba[off + 1], rgba[off + 2])
            pal_idx = palette_map.get(rgb)
            if pal_idx is None:
                pal_idx = len(palette)
                palette_map[rgb] = pal_idx
                palette.append(rgb)
            lid = layer_ids[idx] if layer_ids is not None else 0
            if lid == cur_layer and pal_idx == cur_pal:
                run_len += 1
            else:
                if run_len > 0 and cur_layer >= 0:
                    spans_by_layer.setdefault(cur_layer, []).append([run_x, y, run_len, cur_pal])
                cur_layer = lid
                cur_pal = pal_idx
                run_x = x
                run_len = 1
        if run_len > 0 and cur_layer >= 0:
            spans_by_layer.setdefault(cur_layer, []).append([run_x, y, run_len, cur_pal])

    return palette, spans_by_layer


def _region_name(region_id: int) -> str:
    try:
        return Region(region_id).name
    except ValueError:
        return f"REGION_{region_id}"


def build_aseprite_from_frames(
    frames: list[Frame],
    dest_lua_path: str,
    tags: list[tuple[str, int, int]] | None = None,
    duration_ms: int = 100,
    overwrite: bool = False,
) -> tuple[str, dict[str, Any]]:
    """Build Lua script + ARG dict to materialize PGF semantic frames into a layered .aseprite."""
    if not frames:
        raise ValueError("Expected at least one PGF frame")
    size = int(frames[0].size)

    # Global palette across all frames so color indices stay consistent.
    global_palette: list[tuple[int, int, int]] = []
    global_map: dict[tuple[int, int, int], int] = {}
    all_layers: set[int] = set()
    frame_spans: list[dict[str, list[list[int]]]] = []

    for frame in frames:
        pal, spans = _rgba_palette_and_spans(size, size, frame.rgba, frame.region)
        # Remap local palette indices to global palette
        local_to_global: dict[int, int] = {}
        for local_i, rgb in enumerate(pal):
            gi = global_map.get(rgb)
            if gi is None:
                gi = len(global_palette)
                global_map[rgb] = gi
                global_palette.append(rgb)
            local_to_global[local_i] = gi

        remapped: dict[str, list[list[int]]] = {}
        for lid, runs in spans.items():
            all_layers.add(lid)
            lname = _region_name(lid)
            remapped[lname] = [[x, y, cnt, local_to_global[pi]] for x, y, cnt, pi in runs]
        frame_spans.append(remapped)

    ordered_layer_names = [_region_name(lid) for lid in sorted(all_layers)]
    if not ordered_layer_names:
        ordered_layer_names = ["BASE"]

    tag_dicts = [
        {"name": name, "from": start_1b, "to": end_1b}
        for name, start_1b, end_1b in (tags or [])
    ]

    args: dict[str, Any] = {
        "dest": dest_lua_path,
        "overwrite": bool(overwrite),
        "width": size,
        "height": size,
        "palette": [[r, g, b] for r, g, b in global_palette],
        "layers": ordered_layer_names,
        "frames": frame_spans,
        "tags": tag_dicts,
        "duration_sec": max(0.01, duration_ms / 1000.0),
    }

    lua_body = """
    if not ARG.overwrite and app.fs.isFile(ARG.dest) then
      error("Destination already exists (pass overwrite=true): " .. ARG.dest, 0)
    end
    local spr = Sprite(ARG.width, ARG.height, ColorMode.RGB)
    local pal = Palette(math.max(1, #ARG.palette))
    for i, rgb in ipairs(ARG.palette) do
      pal:setColor(i - 1, Color{ r = rgb[1], g = rgb[2], b = rgb[3], a = 255 })
    end
    spr:setPalette(pal)

    local layer_map = {}
    local first_layer = spr.layers[1]
    first_layer.name = ARG.layers[1]
    layer_map[ARG.layers[1]] = first_layer
    for i = 2, #ARG.layers do
      local lyr = spr:newLayer()
      lyr.name = ARG.layers[i]
      layer_map[ARG.layers[i]] = lyr
    end

    for fidx = 1, #ARG.frames do
      local fr = (fidx == 1) and spr.frames[1] or spr:newEmptyFrame()
      fr.duration = ARG.duration_sec
      local fdata = ARG.frames[fidx]
      for lname, runs in pairs(fdata) do
        local lyr = layer_map[lname]
        if lyr ~= nil then
          local img = Image(ARG.width, ARG.height, ColorMode.RGB)
          for _, run in ipairs(runs) do
            local x0, y, cnt, pi = run[1], run[2], run[3], run[4]
            local rgb = ARG.palette[pi + 1]
            local col = Color{ r = rgb[1], g = rgb[2], b = rgb[3], a = 255 }
            for dx = 0, cnt - 1 do
              img:drawPixel(x0 + dx, y, col)
            end
          end
          spr:newCel(lyr, fidx, img, Point(0, 0))
        end
      end
    end

    for _, t in ipairs(ARG.tags) do
      local tag = spr:newTag(t["from"], t["to"])
      tag.name = t.name
    end

    spr:saveAs(ARG.dest)
    RESULT = {
      file = ARG.dest,
      width = spr.width,
      height = spr.height,
      frames = #spr.frames,
      layers = #ARG.layers,
      layer_names = ARG.layers,
      palette_colors = #ARG.palette,
      tags = #ARG.tags,
    }
    """
    return lua_body, args


def build_aseprite_from_world(
    world: World,
    surface: Surface,
    dest_lua_path: str,
    path_cells: tuple[tuple[int, int], ...] = (),
    overwrite: bool = False,
) -> tuple[str, dict[str, Any]]:
    """Build Lua script + ARG dict to materialize a PGF World Surface into a layered .aseprite."""
    pal, spans = _rgba_palette_and_spans(surface.width, surface.height, surface.rgba, None)
    terrain_runs = spans.get(0, [])

    blocked_tiles: list[list[int]] = []
    for y in range(world.spec.height):
        for x in range(world.spec.width):
            t = world.terrain((x, y))
            if t in (Terrain.WATER, Terrain.ROCK):
                blocked_tiles.append([x * 16, y * 16, 1 if t is Terrain.WATER else 2])

    route_tiles = [[x * 16, y * 16] for x, y in path_cells]

    args: dict[str, Any] = {
        "dest": dest_lua_path,
        "overwrite": bool(overwrite),
        "width": surface.width,
        "height": surface.height,
        "palette": [[r, g, b] for r, g, b in pal],
        "terrain_runs": terrain_runs,
        "blocked_tiles": blocked_tiles,
        "route_tiles": route_tiles,
    }

    lua_body = """
    if not ARG.overwrite and app.fs.isFile(ARG.dest) then
      error("Destination already exists (pass overwrite=true): " .. ARG.dest, 0)
    end
    local spr = Sprite(ARG.width, ARG.height, ColorMode.RGB)
    spr.gridBounds = Rectangle(0, 0, 16, 16)
    local pal = Palette(math.max(1, #ARG.palette))
    for i, rgb in ipairs(ARG.palette) do
      pal:setColor(i - 1, Color{ r = rgb[1], g = rgb[2], b = rgb[3], a = 255 })
    end
    spr:setPalette(pal)

    local terrain_lyr = spr.layers[1]
    terrain_lyr.name = "TERRAIN"
    local t_img = Image(ARG.width, ARG.height, ColorMode.RGB)
    for _, run in ipairs(ARG.terrain_runs) do
      local x0, y, cnt, pi = run[1], run[2], run[3], run[4]
      local rgb = ARG.palette[pi + 1]
      local col = Color{ r = rgb[1], g = rgb[2], b = rgb[3], a = 255 }
      for dx = 0, cnt - 1 do
        t_img:drawPixel(x0 + dx, y, col)
      end
    end
    spr:newCel(terrain_lyr, 1, t_img, Point(0, 0))

    local col_lyr = spr:newLayer()
    col_lyr.name = "COLLISION_MASK"
    col_lyr.opacity = 128
    local c_img = Image(ARG.width, ARG.height, ColorMode.RGB)
    local water_c = Color{ r = 40, g = 120, b = 220, a = 180 }
    local rock_c = Color{ r = 220, g = 60, b = 60, a = 180 }
    for _, bt in ipairs(ARG.blocked_tiles) do
      local bx, by, kind = bt[1], bt[2], bt[3]
      local col = (kind == 1) and water_c or rock_c
      for dy = 0, 15 do
        for dx = 0, 15 do
          c_img:drawPixel(bx + dx, by + dy, col)
        end
      end
    end
    spr:newCel(col_lyr, 1, c_img, Point(0, 0))

    if #ARG.route_tiles > 0 then
      local route_lyr = spr:newLayer()
      route_lyr.name = "ROUTE_OVERLAY"
      route_lyr.opacity = 180
      local r_img = Image(ARG.width, ARG.height, ColorMode.RGB)
      local rc = Color{ r = 255, g = 230, b = 60, a = 220 }
      for _, rt in ipairs(ARG.route_tiles) do
        local rx, ry = rt[1], rt[2]
        for dy = 5, 10 do
          for dx = 5, 10 do
            r_img:drawPixel(rx + dx, ry + dy, rc)
          end
        end
      end
      spr:newCel(route_lyr, 1, r_img, Point(0, 0))
    end

    spr:saveAs(ARG.dest)
    RESULT = {
      file = ARG.dest,
      width = spr.width,
      height = spr.height,
      tile_size = 16,
      grid_columns = math.floor(spr.width / 16),
      grid_rows = math.floor(spr.height / 16),
      blocked_tiles = #ARG.blocked_tiles,
      route_length = #ARG.route_tiles,
      palette_colors = #ARG.palette,
    }
    """
    return lua_body, args


def assess_asset_report(asset: NativeAsset) -> dict[str, Any]:
    """Run PGF's independent structural QA on a NativeAsset."""
    report = assess_asset(asset)
    return {
        "family": asset.spec.family.value,
        "view": asset.spec.view.value,
        "seed": asset.spec.seed,
        "frame_sha256": asset.frame.digest,
        "technical_pass": report.passed,
        "findings": {defect.value: count for defect, count in report.findings},
    }


def export_surface_png(surface: Surface, out_path: Path) -> Path:
    """Save a PGF Surface directly as a lossless PNG."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img = Image.frombytes("RGBA", (surface.width, surface.height), surface.rgba)
    img.save(out_path, format="PNG")
    return out_path


def export_frame_png(frame: Frame, out_path: Path) -> Path:
    """Save a PGF Frame directly as a lossless PNG."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    size = int(frame.size)
    img = Image.frombytes("RGBA", (size, size), frame.rgba)
    img.save(out_path, format="PNG")
    return out_path


def export_sfx_wav(kind: str, seed: int, duration_ms: int, rate: int, out_path: Path) -> dict[str, Any]:
    """Synthesize a deterministic procedural WAV using PGF's audio engine."""
    audio = synthesize(SoundSpec(kind=Sound(kind.lower()), seed=seed, duration_ms=duration_ms, rate=rate))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out_path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(audio.spec.rate)
        wf.writeframes(audio.pcm)
    return {
        "file": str(out_path),
        "kind": audio.spec.kind.value,
        "seed": audio.spec.seed,
        "duration_ms": audio.spec.duration_ms,
        "rate": audio.spec.rate,
        "bytes": len(audio.pcm),
    }


def illuminate_asset(asset: NativeAsset, origin: tuple[int, int], radius: int, strength: int) -> NativeAsset:
    """Re-illuminate an asset using PGF's discrete palette-index lighting."""
    lib = AssetLibrary()
    prog = lib.formulate(asset.spec)
    lit_prog = illuminate(prog, Light(origin=origin, radius=radius, strength=strength))
    frame = NativeAssets().render(lit_prog)
    return NativeAsset(asset.spec, frame)


def compose_world_scene(
    world_width: int,
    world_height: int,
    seed: int,
    out_dir: Path,
) -> dict[str, Any]:
    """Compile a full PGF world surface + sample actors into a PNG scene."""
    fw = build_framework(out_dir / "world.pgf")
    snap = fw.world(WorldSpec(world_width, world_height, seed))
    fw.save(snap)
    surface = fw.map(snap)

    # Compose actors onto a scene surface if large enough
    w_px, h_px = surface.width, surface.height
    placements: list[Placement] = []
    if w_px >= 96 and h_px >= 96:
        hero = fw.asset(AssetSpec(Family.CHARACTER, seed))
        placements.append(Placement(hero, (0, 0), depth=2))
        if w_px >= 192:
            creature = fw.asset(AssetSpec(Family.CREATURE, seed + 1))
            placements.append(Placement(creature, (w_px - 96, 0), depth=1))
    scene_png = out_dir / "world_terrain.png"
    export_surface_png(surface, scene_png)
    actor_png = None
    if placements:
        scene_surf = NativeScene().render(Scene(w_px, h_px, tuple(placements)))
        actor_png = str(export_surface_png(scene_surf, out_dir / "world_actors.png"))

    return {
        "world_digest": snap.world.digest,
        "width_tiles": world_width,
        "height_tiles": world_height,
        "width_px": w_px,
        "height_px": h_px,
        "terrain_png": str(scene_png),
        "actors_png": actor_png,
    }
