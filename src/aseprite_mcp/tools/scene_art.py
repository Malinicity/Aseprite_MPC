"""Tile, scene and UI tools: terrain autotiles, a map composer and framed panels.

They sit next to `svg_to_pixel_art`: props and characters are drawn there (or as SVG inside
`compose_scene`), these tools turn a handful of terrain definitions and a text map into a
layered scene on one closed palette. Output is a layered `.aseprite` to refine by hand.
"""

from __future__ import annotations

import functools
import json
from pathlib import Path
from typing import Any

import numpy as np

from ..app import mcp
from ..core import partpix, scenepix, vectorpix
from ..core.errors import ValidationFailed
from ..core.paths import ensure_output_path
from .vector_art import _STATUS, _write

_MAX_TERRAINS = 8
_MAX_PROPS = 64
_MAX_DECOR = 16
_MAX_MARKS = 12
_TERRAIN_KEYS = {"includes", "base", "marks", "texture_size", "seed", "rim", "lip", "lip_dir",
                 "shadow", "shadow_width", "shadow_dir", "under", "under_width", "inset",
                 "rounding", "fringe", "fringe_seed"}
_PART_KEYS = {"parts", "materials", "palette", "offset", "keyline", "outline_style", "contact_shadow"}
_PROP_KEYS = {"kit", "shade", "flat", "svg", "width", "height", "foot", "map", "legend"} | _PART_KEYS
_MAX_LIGHTS = 32
_DECOR_KEYS = {"prop", "on", "density", "seed"}
_PANEL_KEYS = {"fill", "border", "light", "shade", "ink", "stud"}
_SLOT_KEYS = {"columns", "rows", "size", "gap", "left", "top", "fill", "border", "shade"}


def _hex(c: tuple[int, int, int]) -> str:
    return "#{:02x}{:02x}{:02x}".format(*c)


def _pair(value: Any, name: str) -> tuple[int, int]:
    if not (isinstance(value, (list, tuple)) and len(value) == 2
            and all(isinstance(v, int) and not isinstance(v, bool) for v in value)):
        raise ValidationFailed(f"{name} must be two integers")
    return int(value[0]), int(value[1])


def _number(spec: dict, key: str, default: float, low: float, high: float) -> float:
    value = spec.get(key, default)
    if isinstance(value, bool) or not isinstance(value, (int, float)) \
            or not low <= float(value) <= high:
        raise ValidationFailed(f"{key} must be a number from {low} to {high}")
    return float(value)


def _only_keys(spec: Any, allowed: set[str], what: str) -> dict:
    if not isinstance(spec, dict):
        raise ValidationFailed(f"{what} must be an object")
    extra = sorted(set(spec) - allowed)
    if extra:
        raise ValidationFailed(f"{what} has unknown key(s) {extra}; allowed: {sorted(allowed)}")
    return spec


def _motif(mark: dict, what: str) -> list[tuple[int, int, tuple[int, int, int]]]:
    rows, legend = mark["map"], mark.get("legend")
    if (not isinstance(rows, list) or not 0 < len(rows) <= 32
            or not all(isinstance(r, str) and len(r) <= 32 for r in rows) or not isinstance(legend, dict)):
        raise ValidationFailed(f"{what}: map is 1 to 32 strings of up to 32 characters, with a legend")
    colours = {k: vectorpix.parse_hex(str(v)) for k, v in legend.items()}
    unknown = sorted({c for r in rows for c in r if c not in ". " and c not in colours})
    if unknown:
        raise ValidationFailed(f"{what}: map uses characters with no legend entry: {unknown}")
    return [(x, y, colours[c]) for y, r in enumerate(rows) for x, c in enumerate(r) if c not in ". "]


def _terrain(spec: Any, tile: int, what: str) -> scenepix.Terrain:
    spec = _only_keys(spec, _TERRAIN_KEYS, what)
    if not isinstance(spec.get("includes", ""), str):
        raise ValidationFailed(f"{what}: includes must be a string of map characters")
    if "base" not in spec:
        raise ValidationFailed(f"{what} needs a 'base' colour")
    size = int(_number(spec, "texture_size", tile, 4, scenepix.MAX_TILE))
    marks_in = spec.get("marks", [])
    if not isinstance(marks_in, list) or len(marks_in) > _MAX_MARKS:
        raise ValidationFailed(f"{what}: marks must be a list of at most {_MAX_MARKS}")
    marks, motifs = [], []
    for m in marks_in:
        m = _only_keys(m, {"color", "shape", "count", "map", "legend"}, f"{what} mark")
        if "map" in m:
            motifs.append((_motif(m, f"{what} mark"), int(_number(m, "count", 1, 0, 256))))
            continue
        count = int(_number(m, "count", 1, 0, 256))
        marks.append((vectorpix.parse_hex(str(m.get("color", ""))), str(m.get("shape", "dot")),
                      count))
    texture = scenepix.scatter_texture(size, vectorpix.parse_hex(str(spec["base"])), marks,
                                       int(_number(spec, "seed", 0, 0, 1_000_000)), motifs)
    rim = tuple(vectorpix.parse_hex(str(c)) for c in spec.get("rim", []))
    if len(rim) > 3:
        raise ValidationFailed(f"{what}: rim takes at most 3 colours (outside in)")
    shadow = spec.get("shadow")
    return scenepix.Terrain(
        texture=texture,
        rim=rim,
        shadow=vectorpix.parse_hex(str(shadow)) if shadow else None,
        shadow_width=int(_number(spec, "shadow_width", 2 if shadow else 0, 0, 6)),
        inset=_number(spec, "inset", 0, 0, 12),
        rounding=_number(spec, "rounding", 0, 0, 12),
        shadow_dir=_pair(spec.get("shadow_dir", [0, 1]), "shadow_dir"),
        lip=vectorpix.parse_hex(str(spec["lip"])) if spec.get("lip") else None,
        lip_dir=_pair(spec.get("lip_dir", [-1, -1]), "lip_dir"),
        under=vectorpix.parse_hex(str(spec["under"])) if spec.get("under") else None,
        under_width=int(_number(spec, "under_width", 2, 1, 4)),
        fringe=int(_number(spec, "fringe", 0, 0, 4)),
        fringe_seed=int(_number(spec, "fringe_seed", 0, 0, 1_000_000)),
    )


def _to_pixels(image: np.ndarray) -> vectorpix.Pixels:
    ys, xs = np.nonzero(image[..., 3] > 0)
    return {(int(x), int(y)): (int(image[y, x, 0]), int(image[y, x, 1]), int(image[y, x, 2]))
            for y, x in zip(ys, xs, strict=True)}


def _art(layers: dict[str, np.ndarray], stats: dict) -> vectorpix.PixelArt:
    h, w = next(iter(layers.values())).shape[:2]
    art = vectorpix.PixelArt(w, h)
    for name, image in layers.items():
        art.layers[name] = _to_pixels(image)
    used = {c for px in art.layers.values() for c in px.values()}
    art.palette = sorted(used, key=lambda c: (sum(c), c))
    stats = {**stats, "colors_used": len(art.palette), "warnings": stats.get("warnings", [])}
    art.stats = stats
    return art


def _palette(palette: list[str]) -> list[tuple[int, int, int]]:
    if not palette or len(palette) > vectorpix.MAX_COLORS:
        raise ValidationFailed(f"palette must list 1 to {vectorpix.MAX_COLORS} colours")
    return [vectorpix.parse_hex(c) for c in palette]


@mcp.tool()
def autotile_blob47(
    output: str,
    terrain: dict[str, Any],
    palette: list[str] | None = None,
    tile_size: int = 16,
    columns: int = 8,
    overwrite: bool = False,
) -> dict[str, Any]:
    """Build the 47-tile "blob" autotile set of one terrain as a tile atlas (.aseprite).

    A terrain (path, grass, water, snow) that meets other ground needs a tile for each way
    its neighbours can sit around it: 47 distinct cases once corner neighbours that do not
    matter are folded away. This draws all 47 from a terrain description: a texture, an
    edge made of rim colours (outline outside, lip inside), a shadow cast on what lies beneath,
    and rounded or bushy corners. The tiles continue each other's pattern, so a map made from
    them has no seams.

    The result gives, per tile, its column, row and index (row * columns + column) and a
    256-entry `lookup` from the raw 8-bit neighbour mask to a tile index, ready to use from a
    map: the bits are N=1, NE=2, E=4, SE=8, S=16, SW=32, W=64, NW=128, set when that
    neighbour is the same terrain (the map edge counts as the same terrain).

    Terrain keys:
      base (colour, required) and marks [{color, shape, count}] describe the texture; shapes:
      dot, dash, blade, tuft, stroke, pebble; or {map, legend, count}: a small drawing of up
      to 32 x 32 (an embedded stone, leaf litter, a cracked slab), which is what makes a
      ground look worked. texture_size (default tile_size), seed.
      rim: up to 3 colours, outside in. lip: light colour on the edge facing lip_dir
      (default [-1, -1], light from the top-left). shadow, shadow_width, shadow_dir ([0, 1] =
      falls down). inset: how far the edge sits inside the cell (keep it at least
      shadow_width + 1). rounding: corner radius in pixels. fringe 0 to 3 makes a bushy,
      bumpy edge, up to 4 (fringe_seed varies it). under: a darker colour for the band of
      `under_width` pixels (default 2) on the side away from the light, which gives a raised
      terrain a body. includes: a string of other map characters whose
      cells this terrain also covers (grass that continues under a pond, so the pond does
      not leave a hole in it); used by `compose_scene`.

    Args:
        output: Destination .aseprite (no-clobber unless overwrite).
        terrain: The terrain description above.
        palette: Optional closed palette ("#RRGGBB" strings, up to 64): every pixel snaps to it.
        tile_size: Tile edge in pixels, 4 to 64 (default 16).
        columns: Tiles per atlas row, 1 to 47 (default 8).
        overwrite: Replace `output` if it exists.
    """
    size, cols = int(tile_size), int(columns)
    if not 4 <= size <= scenepix.MAX_TILE or not 1 <= cols <= 47:
        raise ValidationFailed(f"tile_size must be 4..{scenepix.MAX_TILE} and columns 1..47")
    dst = ensure_output_path(output, overwrite=overwrite)
    spec = _terrain(terrain, size, "terrain")
    atlas, where = scenepix.blob_atlas(size, spec, cols)
    if palette:
        atlas = scenepix.snap_to_palette(atlas, _palette(palette))
    art = _art({"tiles": atlas}, {"tiles": 47, "tile_size": size})
    result = _write(art, dst)
    lookup = [where[scenepix.reduce_mask(m)][1] * cols + where[scenepix.reduce_mask(m)][0]
              for m in range(256)]
    result["tiles"] = {str(m): {"column": c, "row": r, "index": r * cols + c}
                       for m, (c, r) in where.items()}
    result["lookup"] = lookup
    result["columns"] = cols
    result["bits"] = "N=1 NE=2 E=4 SE=8 S=16 SW=32 W=64 NW=128 (set = same terrain)"
    return result


def _from_pixels(pixels: vectorpix.Pixels, w: int, h: int) -> np.ndarray:
    image = np.zeros((h, w, 4), np.uint8)
    for (x, y), c in pixels.items():
        image[y, x] = (*c, 255)
    return image


def _foot(spec: dict, key: str, w: int, h: int) -> tuple[int, int]:
    fx, fy = _pair(spec["foot"], "foot")
    if not (0 <= fx < w and 0 <= fy < h):
        raise ValidationFailed(f"prop {key!r}: foot {[fx, fy]} is outside its {w} x {h} sprite")
    return fx, fy


def _cast(spec: Any) -> scenepix.Cast:
    spec = _only_keys(spec, {"color", "fall"}, "cast")
    fall = spec.get("fall", [0.5, 0.2])
    if (not isinstance(fall, list) or len(fall) != 2
            or not all(isinstance(v, (int, float)) and not isinstance(v, bool) and -2 <= v <= 2
                       for v in fall)):
        raise ValidationFailed("cast fall must be two numbers from -2 to 2")
    return scenepix.Cast(vectorpix.parse_hex(str(spec.get("color", "#8890b8"))), (fall[0], fall[1]))


def _air(lighting: dict | None) -> dict[str, Any]:
    """The haze and the drift of the ground, as keyword arguments of the composer."""
    out: dict[str, Any] = {}
    if lighting and "haze" in lighting:
        spec = _only_keys(lighting["haze"], {"color", "near", "far", "strength"}, "haze")
        near, far = int(_number(spec, "near", 160, -256, 4096)), int(_number(spec, "far", 40, -256, 4096))
        if near <= far:
            raise ValidationFailed("haze near must be a lower row of the picture (a larger y) than far")
        out["haze"] = scenepix.Haze(vectorpix.parse_hex(str(spec.get("color", "#8fa6c8"))), near, far,
                                    _number(spec, "strength", 0.4, 0, 1))
    if lighting and "drift" in lighting:
        spec = _only_keys(lighting["drift"], {"size", "strength", "seed"}, "drift")
        out["drift"] = scenepix.Drift(int(_number(spec, "size", 72, 8, 512)),
                                      _number(spec, "strength", 0.2, 0, 0.6),
                                      int(_number(spec, "seed", 0, 0, 1_000_000)))
    return out


def _lighting(spec: Any) -> tuple[tuple[int, int, int], list[scenepix.Light]]:
    spec = _only_keys(spec, {"ambient", "lights", "cast", "haze", "drift"}, "lighting")
    lights = spec.get("lights", [])
    if not isinstance(lights, list) or len(lights) > _MAX_LIGHTS:
        raise ValidationFailed(f"lights must be a list of at most {_MAX_LIGHTS}")
    pools = []
    for light in lights:
        light = _only_keys(light, {"x", "y", "radius", "color", "strength", "poly"}, "light")
        poly = light.get("poly", [])
        if not isinstance(poly, list) or (poly and not 3 <= len(poly) <= 32):
            raise ValidationFailed("a light poly is a list of 3 to 32 [x, y] points")
        pools.append(scenepix.Light(
            int(_number(light, "x", 0, -256, 4096)), int(_number(light, "y", 0, -256, 4096)),
            int(_number(light, "radius", 48, 4, 1024)),
            vectorpix.parse_hex(str(light.get("color", "#ffffff"))),
            _number(light, "strength", 1, 0, 4), tuple(_pair(p, "light poly point") for p in poly)))
    return vectorpix.parse_hex(str(spec.get("ambient", "#ffffff"))), pools


@functools.lru_cache(maxsize=1)
def _kit() -> dict[str, dict]:
    """The ready-made props, by name. Read only: `_from_kit` hands out copies."""
    path = Path(scenepix.__file__).with_name("scene_kit.json")
    return json.loads(path.read_text(encoding="utf-8"))


def _from_kit(spec: Any, key: str) -> Any:
    """A prop named by `kit` becomes its full part list, recoloured by `materials`."""
    if not isinstance(spec, dict) or "kit" not in spec:
        return spec
    spec = _only_keys(spec, {"kit", "materials", "shade", "flat"}, f"prop {key!r}")
    made = _kit().get(str(spec["kit"]))
    if made is None:
        raise ValidationFailed(f"prop {key!r}: no kit prop {spec['kit']!r}; "
                               f"there are {', '.join(sorted(_kit()))}")
    recolour = spec.get("materials", {})
    own = made.get("materials", {})
    if not isinstance(recolour, dict) or set(recolour) - set(own):
        raise ValidationFailed(f"prop {key!r}: materials of this kit prop are {sorted(own)}")
    return {**made, **{k: spec[k] for k in ("shade", "flat") if k in spec},
            **({"materials": {**own, **recolour}} if own else {})}


def _shaded(colours: Any, factor: float) -> Any:
    """Every tone of a ramp darkened, blue least: a prop in front of the light."""
    if isinstance(colours, str):
        r, g, b = vectorpix.parse_hex(colours)
        return _hex((int(r * factor), int(g * factor), min(255, int(b * factor * 1.25))))
    return [_shaded(c, factor) for c in colours] if isinstance(colours, list) else colours


def _prop(spec: Any, key: str, pal: list[tuple[int, int, int]], ink: tuple[int, int, int],
          notes: list[str] | None = None) -> scenepix.Prop:
    spec = _only_keys(spec, _PROP_KEYS, f"prop {key!r}")
    if "parts" in spec:
        if {"svg", "map", "legend"} & set(spec):
            raise ValidationFailed(f"prop {key!r}: give one of 'svg', 'map' or 'parts'")
        for need in ("width", "height", "foot"):
            if need not in spec:
                raise ValidationFailed(f"prop {key!r} needs {need!r}")
        w, h = int(_number(spec, "width", 0, 4, 256)), int(_number(spec, "height", 0, 4, 256))
        paint = spec.get("materials")
        if "shade" in spec:
            factor = _number(spec, "shade", 1, 0.1, 1)
            if not isinstance(paint, dict):
                raise ValidationFailed(f"prop {key!r}: shade needs materials")
            paint = {k: _shaded(v, factor) for k, v in paint.items()}
        built = partpix.compose(
            spec["parts"], w, h, spec.get("palette", {}), ink="#{:02x}{:02x}{:02x}".format(*ink),
            offset=_pair(spec.get("offset", [0, 0]), "offset"), keyline=spec.get("keyline", False),
            materials=paint, outline_style=spec.get("outline_style", "material"),
            contact_shadow=spec.get("contact_shadow", True))
        if notes is not None and built.stats["flat_parts"]:
            notes.append(f"prop {key!r}: {partpix.flat_note(built.stats['flat_parts'])}")
        return scenepix.Prop(_from_pixels(built.flatten(), w, h), _foot(spec, key, w, h))
    if _PART_KEYS & set(spec):
        raise ValidationFailed(f"prop {key!r}: {sorted(_PART_KEYS & set(spec))} need 'parts'")
    if "map" in spec:
        if "svg" in spec:
            raise ValidationFailed(f"prop {key!r}: give either 'svg' or 'map', not both")
        rows, legend = spec["map"], spec.get("legend")
        if not isinstance(rows, list) or not all(isinstance(r, str) for r in rows):
            raise ValidationFailed(f"prop {key!r}: map must be a list of strings")
        if not isinstance(legend, dict) or not legend or "foot" not in spec:
            raise ValidationFailed(f"prop {key!r}: a pixel map needs 'legend' and 'foot'")
        if any(len(k) != 1 or k in ". " for k in legend):
            raise ValidationFailed(f"prop {key!r}: legend keys are single characters other "
                                   "than '.' and space")
        pixels = scenepix.prop_from_map(
            rows, {k: vectorpix.parse_hex(str(v)) for k, v in legend.items()},
            _pair(spec["foot"], "foot"))
        art = scenepix.snap_to_palette(pixels.pixels, pal) if pal else pixels.pixels
        return scenepix.Prop(art, pixels.foot)
    for need in ("svg", "width", "height", "foot"):
        if need not in spec:
            raise ValidationFailed(f"prop {key!r} needs {need!r}")
    w, h = int(_number(spec, "width", 0, 4, 128)), int(_number(spec, "height", 0, 4, 128))
    foot = _foot(spec, key, w, h)
    art = vectorpix.pixelize_svg(str(spec["svg"]), w, h, palette=pal, outline="outer", ink=ink,
                                 outline_strength=0.75, detail=0.3, colors=len(pal))
    return scenepix.Prop(scenepix.snap_to_palette(_from_pixels(art.flatten(), w, h), pal), foot)


_MAX_OVERLAYS = 64
_OVERLAY_TYPES = {"panel", "slots", "text", "sprite"}


def _rgb(spec: dict, key: str, default: str | None = None) -> tuple[int, int, int]:
    value = spec.get(key, default)
    if value is None:
        raise ValidationFailed(f"overlay needs {key!r}")
    return vectorpix.parse_hex(str(value))


def _overlay(canvas: np.ndarray, spec: Any, pal: list[tuple[int, int, int]]) -> None:
    """Draw one UI overlay onto the transparent `ui` canvas."""
    if not isinstance(spec, dict) or spec.get("type") not in _OVERLAY_TYPES:
        raise ValidationFailed(f"an overlay is an object with a 'type' of {sorted(_OVERLAY_TYPES)}")
    kind = spec["type"]
    x, y = int(_number(spec, "x", 0, -256, 4096)), int(_number(spec, "y", 0, -256, 4096))
    if kind == "panel":
        _only_keys(spec, {"type", "x", "y", "width", "height", "colors", "radius", "studs"},
                   "panel overlay")
        c = _only_keys(spec.get("colors"), _PANEL_KEYS, "panel colors")
        for need in ("fill", "border", "light", "shade", "ink"):
            if need not in c:
                raise ValidationFailed(f"panel colors needs {need!r}")
        w, h = int(_number(spec, "width", 0, 12, 512)), int(_number(spec, "height", 0, 12, 512))
        panel = scenepix.ui_panel(
            w, h, fill=_rgb(c, "fill"), border=_rgb(c, "border"), light=_rgb(c, "light"),
            shade=_rgb(c, "shade"), ink=_rgb(c, "ink"),
            radius=int(_number(spec, "radius", 2, 0, 6)), studs=bool(spec.get("studs", False)),
            stud=_rgb(c, "stud") if "stud" in c else None)
        scenepix.blit(canvas, panel, x, y)
    elif kind == "slots":
        _only_keys(spec, {"type", "x", "y", "columns", "rows", "size", "gap", "fill", "border",
                          "shade"}, "slots overlay")
        canvas[:] = scenepix.ui_slots(
            canvas, int(_number(spec, "columns", 3, 1, 32)), int(_number(spec, "rows", 1, 1, 32)),
            int(_number(spec, "size", 18, 6, 64)), int(_number(spec, "gap", 2, 0, 16)), x, y,
            fill=_rgb(spec, "fill"),
            border=_rgb(spec, "border") if spec.get("border") else None,
            shade=_rgb(spec, "shade"))
    elif kind == "text":
        _only_keys(spec, {"type", "x", "y", "text", "color", "shadow"}, "text overlay")
        text = str(spec.get("text", ""))
        if not text or len(text) > 64:
            raise ValidationFailed("text must be 1 to 64 characters")
        scenepix.draw_text(canvas, x, y, text, _rgb(spec, "color"),
                           _rgb(spec, "shadow") if spec.get("shadow") else None)
    else:
        _only_keys(spec, {"type", "x", "y", "map", "legend"}, "sprite overlay")
        rows, legend = spec.get("map"), spec.get("legend")
        if not isinstance(rows, list) or not isinstance(legend, dict) or not legend:
            raise ValidationFailed("a sprite overlay needs 'map' (list of strings) and 'legend'")
        sprite = scenepix.prop_from_map(
            [str(r) for r in rows], {str(k): vectorpix.parse_hex(str(v)) for k, v in legend.items()},
            (0, 0))
        scenepix.blit(canvas, sprite.pixels, x, y)


@mcp.tool()
def compose_scene(
    output: str,
    rows: list[str],
    palette: list[str],
    base: dict[str, Any],
    terrains: dict[str, dict[str, Any]] | None = None,
    props: dict[str, dict[str, Any]] | None = None,
    decor: list[dict[str, Any]] | None = None,
    placements: list[dict[str, Any]] | None = None,
    overlays: list[dict[str, Any]] | None = None,
    order: str = "",
    tile_size: int = 16,
    prop_shadow: str | None = None,
    lighting: dict[str, Any] | None = None,
    ink: str = "#1d1530",
    overwrite: bool = False,
) -> dict[str, Any]:
    """Compose a top-down scene from a text map into a two-layer .aseprite on a closed palette.

    `rows` is the map, one string per row, one character per cell: '.' is the base ground,
    a character listed in `terrains` is that terrain (drawn over the base, edges and corners
    handled for you, in the order given by `order`, later on top), a character listed in
    `props` is a sprite standing on that cell. `decor` scatters props (flowers, tufts, small
    rocks) over a terrain at a density, placed by a fixed hash so the scene is deterministic.

    Layers: `ground` (terrain plus prop shadows) and `props` (every sprite, y-sorted so lower
    ones overlap higher ones). Every pixel is snapped to `palette`, so the scene uses exactly
    that closed colour set.

    Terrain objects use the keys of `autotile_blob47`. A prop is either
    {svg, width, height, foot}: an SVG drawn for that size (see `svg_to_pixel_art` for how to
    draw), reduced here with the scene palette; or {parts, materials, width, height, foot},
    the best-looking route for trees, rocks, ruins and figures: the parts of
    `compose_sprite_parts`, with its palette, offset, keyline, outline_style (here "material"
    by default) and contact_shadow (here true); or {map, legend, foot}: a pixel map, one
    character per pixel ('.' transparent, every other character a key of `legend` giving
    "#RRGGBB"), the hand-placed route for small props and characters. `foot` is the [x, y]
    pixel of the sprite that sits on the middle of the bottom edge of its cell.

    A prop may come from the kit: {"kit": name, "materials": {keys: colour or list}, "shade":
    0.1 to 1}. `materials` recolours it (keep its keys) and `shade` darkens it for the
    foreground. The kit holds finished props: pine-small, pine-slim, pine-tall, pine-broad,
    ancient-tree, bough-a/b, bush-small/large/wide, fern, grass-short/full/light/flowers/dry,
    glow-mushrooms, log, fallen-branches, earth-bank(-left/-right), pond, well, well-paving,
    rune-stone-low/tall, rock-grey, rock-sand(-large), outcrop(-b), pebbles-a/b, crystals-a/b,
    city-wall-tower, city-wall-gate, pilaster, column-a/b, obsidian-altar, altar-paving,
    stall-red/teal, pots, rug-red/teal, palm-left/right, lantern. The boughs hang from the
    top edge of the picture (place them at y 30 to 44); an earth-bank goes behind everything,
    at the foot of the far trees. Two whole scenes made with it
    are in master_skill_get_guidance("templates/scene-forest-night.json") and
    ("templates/scene-desert-altar.json"): start from the nearer one.

    A prop with `flat: true` lies on the ground (a pit, a paved floor, a fallen root): it is
    painted into the ground layer, under every other prop, and casts no shadow.

    `placements` puts a prop at an exact pixel, whatever the terrain under it: {prop, x, y}
    where (x, y) is where the sprite's `foot` lands on the canvas; a prop is then listed in
    `props` under any unused character. Use it for anything that must not sit on a cell grid
    (trees across terrain edges, characters, a prop on grass when the base is dirt).

    Decor is {prop, on, density 0-1, seed}; `on` is a terrain
    character, or null for the base ground.

    Args:
        output: Destination .aseprite (no-clobber unless overwrite).
        rows: The map; every row the same length. Up to 9216 cells and 1,048,576 pixels.
        palette: The closed palette, "#RRGGBB" strings (up to 64). An empty list lets the tool
            choose up to 64 from the finished picture, which is the right way with `lighting`
            (a palette made for daylight turns lit grass brown); not with svg props.
        base: Terrain object for the ground that fills the whole map.
        terrains: {character: terrain object}, up to 8.
        props: {character: prop object}, up to 64.
        decor: List of decor objects, up to 16.
        placements: List of {prop, x, y} objects, up to 1000.
        overlays: UI drawn on a third layer `ui`, in order, up to 64: {type: "panel", x, y,
            width, height, colors: {fill, border, light, shade, ink[, stud]}, radius, studs};
            {type: "slots", x, y, columns, rows, size, gap, fill, shade[, border]} (flat tiles
            with a darker lower edge, or recessed boxes when `border` is given); {type:
            "text", x, y, text, color[, shadow]} in a 4 x 5 pixel font (A-Z 0-9 - : . / + !);
            {type: "sprite", x, y, map, legend} a hand-drawn pixel map (icon, portrait).
        order: Terrain characters from bottom to top; default is the order of `terrains`.
        tile_size: Cell edge in pixels, 4 to 64 (default 16).
        prop_shadow: Colour of a small flat shadow under every prop, or null for none.
        lighting: {ambient: colour, lights: [{x, y, radius, color, strength}]} baked into
            ground and props: everything is multiplied by `ambient` (a cold dark tone for
            night or deep forest) and each light adds a stepped oval pool. Pass an
            empty `palette` with it. `cast`: {color, fall: [x, y]} lays the silhouette of every
            standing prop on the ground as a shadow that multiplies it by `color`; `fall` is
            how far one pixel of height reaches (default [0.5, 0.2], light from the upper
            left). A light with `poly`: [[x, y], ...] is an evenly lit shaft instead of a pool.
            `haze`: {color, near, far, strength} fades the ground and each standing prop into
            the air from row `near` (none) up to row `far`, which is what gives depth.
            `drift`: {size, strength, seed} lays broad lighter and darker areas over the
            ground, so a repeated texture does not read as one flat sheet. Leave `lighting`
            out when the game engine does it.
        ink: Keyline colour for the props.
        overwrite: Replace `output` if it exists.
    """
    size = int(tile_size)
    terrains = terrains or {}
    props = props or {}
    decor = decor or []
    if len(terrains) > _MAX_TERRAINS or len(props) > _MAX_PROPS or len(decor) > _MAX_DECOR:
        raise ValidationFailed(f"at most {_MAX_TERRAINS} terrains, {_MAX_PROPS} props, "
                               f"{_MAX_DECOR} decor entries")
    for key in (*terrains, *props):
        if len(key) != 1 or key == ".":
            raise ValidationFailed(f"map keys are single characters other than '.', got {key!r}")
    clash = set(terrains) & set(props)
    if clash:
        raise ValidationFailed(f"{sorted(clash)} are listed as both terrain and prop")
    if not isinstance(rows, list) or not all(isinstance(r, str) for r in rows):
        raise ValidationFailed("rows must be a list of strings")
    dst = ensure_output_path(output, overwrite=overwrite)
    free = not palette   # no palette given: choose one from the finished picture
    if free and any("svg" in v for v in props.values() if isinstance(v, dict)):
        raise ValidationFailed("props drawn as svg are reduced to the scene palette: give one")
    pal = [] if free else _palette(palette)
    ink_rgb = vectorpix.parse_hex(ink)
    base_t = _terrain(base, size, "base")
    terr = {k: _terrain(v, size, f"terrain {k!r}") for k, v in terrains.items()}
    sprites = {}
    notes: list[str] = []
    for k, v in props.items():
        own = None if isinstance(v, dict) and "kit" in v else notes       # kit props are finished
        v = _from_kit(v, k)
        made = _prop(v, k, pal, ink_rgb, own)
        if not isinstance(v.get("flat", False), bool):
            raise ValidationFailed(f"prop {k!r}: flat must be true or false")
        sprites[k] = scenepix.Prop(made.pixels, made.foot, v.get("flat", False))
    mood = _lighting(lighting) if lighting is not None else None
    cast = _cast(lighting["cast"]) if lighting and "cast" in lighting else None
    decors = []
    for d in decor:
        d = _only_keys(d, _DECOR_KEYS, "decor")
        decors.append(scenepix.Decor(str(d.get("prop", "")), d.get("on"),
                                     _number(d, "density", 0.1, 0, 1),
                                     int(_number(d, "seed", 0, 0, 1_000_000))))
    shadow = vectorpix.parse_hex(prop_shadow) if prop_shadow else None
    if len(placements or []) > 1000:
        raise ValidationFailed("at most 1000 placements")
    pins = []
    for pl in placements or []:
        pl = _only_keys(pl, {"prop", "x", "y"}, "placement")
        pins.append((str(pl.get("prop", "")), int(_number(pl, "x", 0, -256, 4096)),
                     int(_number(pl, "y", 0, -256, 4096))))
    includes = {k: str(v.get("includes", "")) for k, v in terrains.items()
                if v.get("includes")}
    ground, standing = scenepix.compose_scene(rows, size, base_t, terr, sprites, order,
                                              shadow, decors, pins, includes, cast, **_air(lighting))
    if mood:
        ground, standing = (scenepix.relight(im, *mood) for im in (ground, standing))
    if free:
        # the ground covers most of the picture: without a share of their own, the figures
        # would lose their colours to it
        share = vectorpix.MAX_COLORS * 2 // 5
        floor = scenepix.choose_palette([ground], share)
        pal = (floor + scenepix.choose_palette([standing], vectorpix.MAX_COLORS - len(floor))
               if standing[..., 3].any() else floor)
    ground = scenepix.snap_to_palette(ground, pal)
    standing = scenepix.snap_to_palette(standing, pal)
    layers = {"ground": ground, "props": standing}
    if overlays:
        if len(overlays) > _MAX_OVERLAYS:
            raise ValidationFailed(f"at most {_MAX_OVERLAYS} overlays")
        ui = np.zeros_like(ground)
        for spec in overlays:
            _overlay(ui, spec, pal)
        layers["ui"] = scenepix.snap_to_palette(ui, pal)
    art = _art(layers,
               {"cells": [len(rows[0]), len(rows)], "tile_size": size,
                "terrains": sorted(terrains), "props": sorted(props), "decor": len(decors)})
    result = _write(art, dst)
    missing = [k for k in ("haze", "drift", "cast") if k not in (lighting or {})]
    if len(rows) * len(rows[0]) * size * size >= 240 * 135 and missing:
        notes.append(f"a scene this large looks flat without lighting.{', lighting.'.join(missing)}")
    result["warnings"] = [*result.get("warnings", []), *notes]
    result["palette_closed"] = set(result["palette"]) <= {_hex(c) for c in pal}
    return result


@mcp.tool()
def make_ui_panel(
    output: str,
    width: int,
    height: int,
    colors: dict[str, str],
    radius: int = 2,
    studs: bool = False,
    slots: dict[str, Any] | None = None,
    overwrite: bool = False,
) -> dict[str, Any]:
    """Draw a framed UI panel (inventory window, dialogue box) that stretches as a 9-slice.

    The panel has an ink outline, a border band, a light edge on the top and left and a shade
    edge on the bottom and right, and a flat fill. Optionally an inventory grid of recessed
    slots is drawn inside. The result reports `nine_slice`: the margin in pixels to cut from
    every side so the corners and edges survive stretching.

    Args:
        output: Destination .aseprite (no-clobber unless overwrite).
        width: Panel width, 12 to 256.
        height: Panel height, 12 to 256.
        colors: {fill, border, light, shade, ink} as "#RRGGBB" (stud optional).
        radius: Corner radius in pixels, 0 to 6.
        studs: Draw a corner stud on each corner.
        slots: Optional {columns, rows, size, gap, left, top, fill, border, shade}.
        overwrite: Replace `output` if it exists.
    """
    w, h, r = int(width), int(height), int(radius)
    if not (12 <= w <= 256 and 12 <= h <= 256 and 0 <= r <= 6):
        raise ValidationFailed("width and height must be 12..256 and radius 0..6")
    colors = _only_keys(colors, _PANEL_KEYS, "colors")
    for need in ("fill", "border", "light", "shade", "ink"):
        if need not in colors:
            raise ValidationFailed(f"colors needs {need!r}")
    c = {k: vectorpix.parse_hex(str(v)) for k, v in colors.items()}
    dst = ensure_output_path(output, overwrite=overwrite)
    panel = scenepix.ui_panel(w, h, fill=c["fill"], border=c["border"], light=c["light"],
                              shade=c["shade"], ink=c["ink"], radius=r, studs=bool(studs),
                              stud=c.get("stud"))
    if slots:
        s = _only_keys(slots, _SLOT_KEYS, "slots")
        panel = scenepix.ui_slots(
            panel, int(_number(s, "columns", 3, 1, 32)), int(_number(s, "rows", 2, 1, 32)),
            int(_number(s, "size", 18, 6, 64)), int(_number(s, "gap", 2, 0, 16)),
            int(_number(s, "left", 6, 0, 256)), int(_number(s, "top", 6, 0, 256)),
            fill=vectorpix.parse_hex(str(s.get("fill", colors["shade"]))),
            border=vectorpix.parse_hex(str(s.get("border", colors["ink"]))),
            shade=vectorpix.parse_hex(str(s.get("shade", colors["ink"]))))
    art = _art({"panel": panel}, {"panel": [w, h]})
    result = _write(art, dst)
    result["nine_slice"] = {"margin": r + 3, "note": "cut this many pixels from each side"}
    result["status"] = _STATUS
    return result
