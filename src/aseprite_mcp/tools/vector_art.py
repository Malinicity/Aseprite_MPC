"""Vector-to-pixel-art tools: draw in SVG (or bring a picture), get true pixel art in layers.

The model's strongest drawing medium is not a grid of pixels but shapes: curves, overlapping
fills, shade shapes clipped to a form. These tools take that drawing and do the part a
grid-drawer cannot: reduce it to a fixed pixel grid with one shared palette, keep thin dark
lines and small glints from being outvoted, remove stray specks and add a keyline. The
result is a layered `.aseprite` to refine pixel by pixel with the editing tools.
"""

from __future__ import annotations

import contextlib
import io
import os
import tempfile
from pathlib import Path
from typing import Any

import numpy as np
from mcp.server.mcpserver import Image as McpImage
from PIL import Image, ImageDraw

from ..app import mcp
from ..core import asefile, charkit, charkit_anim, partpix, vectorpix
from ..core.errors import ValidationFailed
from ..core.paths import discard_selection_sidecar, ensure_output_path, scratch_folder
from ..core.runner import AsepriteError, run_cli, run_lua
from .common import lua_path, resolve_path
from .image import check_image_dimensions

_STATUS = ("TECHNICAL_PASS only: the grid, palette and layers are valid. Whether the art is good "
           "is decided by looking at it next to the reference at the same scale "
           "(compare_with_reference) and by refining it by hand, never by these numbers.")

_WRITE_LUA = """
local spr = Sprite(ARG.width, ARG.height, ColorMode.RGB)
local pal = Palette(math.max(1, #ARG.palette))
for i, c in ipairs(ARG.palette) do
  pal:setColor(i - 1, Color{ r = c[1], g = c[2], b = c[3], a = 255 })
end
spr:setPalette(pal)
local first = true
for _, layer in ipairs(ARG.layers) do
  local lyr
  if first then lyr = spr.layers[1]; first = false else lyr = spr:newLayer() end
  lyr.name = layer.name
  local img = Image(ARG.width, ARG.height, ColorMode.RGB)
  for _, run in ipairs(layer.runs) do
    local col = Color{ r = run[4], g = run[5], b = run[6], a = 255 }
    for dx = 0, run[3] - 1 do img:drawPixel(run[1] + dx, run[2], col) end
  end
  spr:newCel(lyr, 1, img, Point(0, 0))
end
spr:saveAs(ARG.dst)
RESULT = { width = spr.width, height = spr.height, layers = #ARG.layers }
"""


_WRITE_ANIM_LUA = """
local spr = Sprite(ARG.width, ARG.height, ColorMode.RGB)
local pal = Palette(math.max(1, #ARG.palette))
for i, c in ipairs(ARG.palette) do
  pal:setColor(i - 1, Color{ r = c[1], g = c[2], b = c[3], a = 255 })
end
spr:setPalette(pal)
local layers = {}
for i, name in ipairs(ARG.names) do
  local lyr
  if i == 1 then lyr = spr.layers[1] else lyr = spr:newLayer() end
  lyr.name = name
  layers[i] = lyr
end
for f, frame in ipairs(ARG.frames) do
  if f > 1 then spr:newEmptyFrame(f) end
  spr.frames[f].duration = frame.duration / 1000
  for _, cel in ipairs(frame.cels) do
    local img = Image(ARG.width, ARG.height, ColorMode.RGB)
    for _, run in ipairs(cel.runs) do
      local col = Color{ r = run[4], g = run[5], b = run[6], a = 255 }
      for dx = 0, run[3] - 1 do img:drawPixel(run[1] + dx, run[2], col) end
    end
    spr:newCel(layers[cel.layer], f, img, Point(0, 0))
  end
end
for _, t in ipairs(ARG.tags) do
  local tag = spr:newTag(t.from, t.to)
  tag.name = t.name
  if t.once then tag.repeats = 1 end
end
spr:saveAs(ARG.dst)
RESULT = { frames = #spr.frames, tags = #spr.tags }
"""


def _runs(pixels: vectorpix.Pixels) -> list[list[int]]:
    """Horizontal runs [x, y, length, r, g, b], so a large layer is not one table row per pixel."""
    out: list[list[int]] = []
    by_row: dict[int, list[tuple[int, tuple[int, int, int]]]] = {}
    for (x, y), c in pixels.items():
        by_row.setdefault(y, []).append((x, c))
    for y in sorted(by_row):
        row = sorted(by_row[y])
        x0, c0, n = row[0][0], row[0][1], 1
        for (x, c) in row[1:]:
            if c == c0 and x == x0 + n:
                n += 1
            else:
                out.append([x0, y, n, *c0])
                x0, c0, n = x, c, 1
        out.append([x0, y, n, *c0])
    return out


def _hex(c: tuple[int, int, int]) -> str:
    return "#{:02x}{:02x}{:02x}".format(*c)


def _parse_palette(palette: list[str] | None) -> list[tuple[int, int, int]] | None:
    if not palette:
        return None
    if len(palette) > vectorpix.MAX_COLORS:
        raise ValidationFailed(f"palette has {len(palette)} colours; the limit is {vectorpix.MAX_COLORS}")
    return [vectorpix.parse_hex(c) for c in palette]


def _write(art: vectorpix.PixelArt, dst: Path) -> dict[str, Any]:
    layers = [{"name": name, "runs": _runs(px)} for name, px in art.layers.items() if px]
    if not layers:
        raise ValidationFailed("nothing to write: every layer is empty")
    discard_selection_sidecar(dst)
    run_lua(_WRITE_LUA, {"dst": lua_path(dst), "width": art.width, "height": art.height,
                         "palette": [list(c) for c in art.palette], "layers": layers})
    return {
        "path": str(dst),
        "size": [art.width, art.height],
        "layers": [layer["name"] for layer in layers],
        "palette": [_hex(c) for c in art.palette],
        "stats": art.stats,
        "status": _STATUS,
        "next": ("render_preview(views=['color','value','silhouette']) to look; refine with "
                 "get_pixels(format='map') + draw_pixel_map on the right layer; then "
                 "compare_with_reference."),
    }


def _check_play_once(play_once: list[str] | None, animations: dict[str, Any] | None) -> None:
    if play_once is None:
        return
    if not isinstance(play_once, list) or not all(isinstance(n, str) for n in play_once):
        raise ValidationFailed("play_once must be a list of animation names")
    names = list(animations) if isinstance(animations, dict) else []
    unknown = [n for n in play_once if n not in names]
    if unknown:
        raise ValidationFailed(f"play_once names {unknown[0]!r}, which is not in animations; "
                               f"known: {', '.join(map(str, names)) or 'none'}")


def _write_animation(anim: partpix.Animation, dst: Path, once: list[str] | None = None) -> dict[str, Any]:
    if not anim.layers:
        raise ValidationFailed("nothing to write: every layer is empty")
    first = anim.frames[0][1]
    colours = sorted({c for _, art in anim.frames for c in art.palette})
    frames = [{"duration": ms,
               "cels": [{"layer": i, "runs": _runs(art.layers[name])}
                        for i, name in enumerate(anim.layers, 1) if art.layers.get(name)]}
              for ms, art in anim.frames]
    discard_selection_sidecar(dst)
    run_lua(_WRITE_ANIM_LUA, {
        "dst": lua_path(dst), "width": first.width, "height": first.height,
        "palette": [list(c) for c in colours], "names": anim.layers, "frames": frames,
        "tags": [{"name": n, "from": a, "to": b, "once": n in (once or [])} for n, a, b in anim.tags]})
    warnings = [f"{anim.clipped} pixels fall outside the canvas and were cut; "
                "make the canvas larger or change 'offset'"] if anim.clipped else []
    return {
        "path": str(dst),
        "size": [first.width, first.height],
        "layers": anim.layers,
        "palette": [_hex(c) for c in colours],
        "frames": len(anim.frames),
        "tags": {n: [a, b] for n, a, b in anim.tags},
        "stats": {"clipped_pixels": anim.clipped, "colors_used": len(colours), "warnings": warnings},
        "status": _STATUS,
        "next": ("export_tag_gif to watch each tag; render_preview on single frames; "
                 "validate_loop for the seam."),
    }


def _options(colors, palette, outline, outline_strength, ink, detail, cleanup, seed,
             shade=0.0, light="top-left", volume=0.0, max_colors=0,
             volume_style="round") -> dict:
    vectorpix.check_colors(int(colors))
    return {
        "colors": int(colors),
        "palette": _parse_palette(palette),
        "outline": outline,
        "outline_strength": float(outline_strength),
        "ink": vectorpix.parse_hex(ink),
        "detail": float(detail),
        "cleanup": bool(cleanup),
        "seed": int(seed),
        "shade": float(shade),
        "light": str(light),
        "volume": float(volume),
        "max_colors": int(max_colors),
        "volume_style": str(volume_style),
    }


@mcp.tool()
def svg_to_pixel_art(
    svg: str,
    output: str,
    width: int,
    height: int,
    colors: int = 20,
    palette: list[str] | None = None,
    supersample: int = 8,
    outline: str = "outer",
    outline_strength: float = 0.62,
    ink: str = "#241a2e",
    detail: float = 0.4,
    cleanup: bool = True,
    seed: int = 0,
    shade: float = 0.0,
    light: str = "top-left",
    volume: float = 0.0,
    max_colors: int = 0,
    volume_style: str = "round",
    overwrite: bool = False,
) -> dict[str, Any]:
    """Turn an SVG drawing into true pixel art: a layered .aseprite on a fixed pixel grid.

    This is the route for detailed subjects larger than about 64 px (a boss, a large prop,
    a portrait): draw the subject as SVG shapes, where curves, overlaps and clipped shade
    shapes are easy, and let this reduce it to pixels. Each output pixel takes the palette
    colour that wins a vote over the block of source pixels it stands for; a colour far
    from the block's average is favoured (`detail`) so a thin dark line or a bright
    catchlight is not outvoted. A lone pixel nearly the colour of its surroundings is absorbed; a lone
    pixel that differs a lot (an eye, a glint) is kept.

    How to draw for it, learned from measured results:
      * Use a viewBox with the same aspect as `width` x `height`. The figure should fill
        it, leaving about 1/50 of margin for the keyline.
      * Size matters more than anything: a face or a hand is decided pixel by pixel. A
        game sprite of 20 to 64 px looks finished when built with `compose_sprite_parts`
        instead; reducing a drawing to that size gives soft, vector-like shapes.
      * Strokes: use thin outlines or none, and let `outline="outer"` draw the keyline. A
        stroke thicker than one output pixel eats the small shapes inside it.
      * Shade with flat shapes (a lit side, a shadow side, a core shadow), not gradients:
        a gradient turns into noisy bands once the palette is small.
      * Not allowed in the SVG: text, images, scripts, animation, links to anything outside
        the drawing (only `#id`), a doctype or entities.
      * Layers: wrap groups as `<g id="layer-body">`, `<g id="layer-weapon">`... bottom to
        top. Each becomes its own Aseprite layer (gradients and clip paths in `<defs>` are
        shared). Without any, the drawing is one layer `art`. The keyline is a layer
        `outline` on top.

    Args:
        svg: The SVG markup (at most 1,000,000 characters).
        output: Destination .aseprite path (no-clobber unless overwrite).
        width: Final canvas width in pixels, 4 to 256, including the 1 px keyline margin.
        height: Final canvas height in pixels, 4 to 256.
        colors: Palette size to derive from the drawing, 2 to 64 (default 20). Ignored when
            `palette` is given.
        palette: Fixed palette as "#RRGGBB" strings (up to 64) to use instead of deriving
            one, so a whole set of assets shares colours. Every pixel snaps to these.
        supersample: Source pixels per output pixel on each axis, 1 to 16 (default 8).
        outline: "outer" adds a keyline around the figure (default); "parts" also draws a
            dark line on each layer where a layer above it ends, so arms, head and torso read
            as separate masses; "none" adds nothing.
        outline_strength: How far the keyline colour moves from the figure's edge colour
            toward `ink`, 0 to 1 (default 0.62): each edge keeps its own hue, darkened.
        ink: Keyline colour the edge colours darken toward.
        detail: 0 to 1; how strongly a small, different colour beats the block's majority.
            0 is plain majority vote (default 0.4).
        cleanup: Absorb isolated near-duplicate pixels (default True).
        seed: Palette derivation seed; the same drawing and seed give the same pixels.
        shade: 0 to 1 (default 0 = off). Adds a hue-shifted shadow band on the side of each
            flat region away from `light` and a highlight band on the side facing it. A modest
            volume pass for flat drawings; it roughly doubles the colour count and softens
            small faces, so draw your own shade shapes where it matters. With a locked
            `palette` the bands snap to colours that palette has.
        light: Where the light comes from: top-left (default), top, top-right, left, right.
        volume: 0 to 1 (default 0 = off). Treats every layer as a rounded solid lit from
            `light` and paints five hue-shifted tones (deep shadow to highlight) over its flat
            colours, with a short shadow cast on the layers under it. This is what gives a
            monster or character form: draw one layer per mass (each arm, leg, head, stone) in
            one or two flat colours. Layers named `detail...` (eyes, teeth, buckles) are left
            exactly as drawn and get no part line; layers named `flat...` (a face) are not
            shaded but still get lines. 0.8 to 1 is a normal setting for monsters, about 0.6
            for small chibi characters.
        max_colors: 0 (default, no limit) or 2 to 64: merge the closest colours of the result
            until at most this many remain (volume and part lines add tones).
        volume_style: "round" (default) grades each mass smoothly, good for large monsters;
            "cel" paints hard-edged bands (shadow crescent, lit rim), the usual look for
            small characters and clean sprite work.
        overwrite: Replace `output` if it exists.
    """
    dst = ensure_output_path(output, overwrite=overwrite)
    opts = _options(colors, palette, outline, outline_strength, ink, detail, cleanup, seed,
                    shade, light, volume, max_colors, volume_style)
    art = vectorpix.pixelize_svg(svg, int(width), int(height), supersample=int(supersample), **opts)
    return _write(art, dst)


@mcp.tool()
def compose_sprite_parts(
    parts: list[dict[str, Any]],
    palette: dict[str, str],
    output: str,
    width: int,
    height: int,
    ink: str = "#140a12",
    offset: list[int] | None = None,
    overwrite: bool = False,
    keyline: bool = False,
    animations: dict[str, list[dict[str, Any]]] | None = None,
    materials: dict[str, str | list[str]] | None = None,
    outline_style: str = "ink",
    contact_shadow: bool = False,
    play_once: list[str] | None = None,
) -> dict[str, Any]:
    """Build a game sprite from hand-placed parts at its final size, each closed by a 1 px line.

    This is the route that gives finished-looking monsters and characters. Work at the size
    the sprite will have in the game, which is small: a chibi hero is about 20x34 to 31x50,
    a monster about 36x45 to 50x54, a boss up to 96. Drawing at twice the size and scaling
    down looks smooth and vector-like.

    How to draw with it, learned from measured results:
      * One part per mass, back to front: far limbs, torso, near limbs, head, weapon. The
        line each part draws over the ones under it is what separates arm from chest.
      * Leave air between legs, under arms and between wing and head; a silhouette with no
        gaps reads as a blob.
      * Shade inside each part with 3 to 5 tones of one hue-shifted ramp, as characters:
        light on the upper left, a darker band on the lower right, a 2 to 4 px glint.
      * Finish with `dots` for eyes, teeth, claws, cracks, straps and glints.
      * For monsters use `keyline=True` and give inner parts `outline` as a dark tone of
        their own material: black goes around the figure and into deep overlaps only. A
        black line around every block reads as a jointed toy.
      * One light over the whole figure: the head and shoulders brighter, legs and far
        limbs a tone darker. Muted colours, big flat planes of light, then `grain`.
      * For RPG characters of about 34 px set `materials`, `outline_style="material"` and
        `contact_shadow=True`, and read `stats.finish`: it compares the figure with numbers
        measured on finished sprites and says what to fix. Inside every band is necessary,
        never enough: look at it beside a reference.
      * Look with render_preview, move rows or parts, build again with overwrite.
      * To animate, pass `animations`: the same parts, moved by group, one frame per entry.
        Idle: chest, arms and head down 1 px and back over 4 frames of about 180 ms, legs
        still. Walk: 4 to 8 frames, one foot lifting and coming forward while the other
        slides back, the body 1 px lower on the contact frames, arms swinging against the
        legs. Name every part, eyes and cracks included, so details travel with their mass.

    Args:
        parts: Painted in order. Each is an object with `x`, `y` (top left, default 0) and
            one of:
              `rows`: list of strings, one character per pixel, `.` transparent;
              `poly`: [[x,y], ...] a filled polygon with `color` (3 to 64 corners);
              `line`: [[x,y], ...] a thick stroke (bones, blades, straps) with `color` and
                  `width` (1 to 16);
              `limb`: [[x,y], ...] a smooth curve with `color` and `widths` (1 to 48 each, start
                  to end) that tapers along it: arms, roots, tails, branches, horns;
              `dots`: [[x,y] or [x,y,w,h], ...] pixels or small blocks with `color`.
            `outline` (default true for rows, poly and line, false for dots) draws the
            line around it: true for the ink, or a palette key for a coloured line.
            `planes`: list of shapes (same forms, coordinates relative to the part) that
            repaint light and shade inside the part and never leave it.
            A plane may take `shift` (-8 to 8) instead of `color`: it moves whatever material is
            there that many tones along its ramp (needs `materials`).
            `surface`: {`kind`, `size` (2 to 32, default 6), `bevel` (1 to 24, how far the
            edge rounds, default 4), `seed`, `flow` [x, y], `tone`, `contrast` (20 to 250)}:
            models the whole part with its material ramp, lit from the upper left, the drawn
            key being the middle tone. Kinds: stone, crystal, bark, leaves, needles, fur,
            scales, smooth. Use it on every mass of a monster, tree, wall or rock, many
            small parts rather than one large one; flat polygons look unfinished next to a
            character. Keep faces and emblems as hand-placed rows.
            `strands`: {`on`, `from`: [x, y], `width`, `depth`, `seed`} or a list: combs the
            material that holds key `on` into locks or folds running away from a point given
            relative to the part, keeping the light where it was drawn. Use it on all hair
            (`from` at the crown) and on skirts and robes (`from` 14 px above the waist, width
            1); alternating tones typed pixel by pixel look like knitting.
            `grain`: {`color` or `rows`, `every`, `on`, `seed`} or a list of them. With
            `rows` (a motif of up to 16 x 16, same characters as a part) whole copies are
            stamped inside the part, never touching each other: leaf clusters, bricks,
            grass tufts, scales. With `color`: single pixels of
            that tone, about one in `every`, only over the `on` characters if given.
            `name` groups consecutive parts into one layer (a part without a name joins
            the layer before it); name the pieces you will animate.
        palette: Character to "#RRGGBB", up to 64. `k` is the line colour unless given here.
        output: Destination .aseprite path (no-clobber unless overwrite).
        width: Canvas width, 4 to 256. Leave 2 or 3 px of margin.
        height: Canvas height, 4 to 256.
        ink: Line colour (near black, slightly coloured).
        offset: [x, y] added to every part, to make margin without renumbering.
        overwrite: Replace `output` if it exists.
        keyline: Put the ink around the whole figure (its own layer) and draw part lines
            only where a part covers another.
        animations: {tag: [frame, ...]}, for example {"idle": [...], "walk": [...]}; up to
            128 frames in all. A frame is {"move": {group: [dx, dy]},
            "lean": {group: px}, "hide": [group, ...], "duration": ms (default 120)}, groups
            being the part names; {} is the figure as drawn. `lean` slants a group: its top
            row stays, its bottom row moves px (a leg that steps, a sleeve, a tail). Parts move
            as drawn, so their grain does not shimmer.
        materials: {"keys from dark to light": base colour}, for example {"12345": "#3f6fa0"}:
            each key becomes a tone of one ramp, shadows colder, lights warmer, the base in the
            middle. A list of colours, one per key, sets them by hand. Change the base colour to
            recolour a character. May replace `palette` (pass {}).
        outline_style: "ink" (default) draws every line in `ink`; "material" tints the line of
            the lit side (left and top) with the dark of the material it closes.
        contact_shadow: Darken by one tone the material just below and right of a part that
            covers it. Only over keys that belong to `materials`.
        play_once: Animation names that play one time and stop (an attack, a spell, a fall); the
            rest loop. Exports to Godot and GIF follow it.
    """
    _check_play_once(play_once, animations)
    dst = ensure_output_path(output, overwrite=overwrite)
    shift = tuple(offset) if offset is not None else (0, 0)
    finish = {"materials": materials, "outline_style": outline_style, "contact_shadow": contact_shadow}
    if animations is not None:
        return _write_animation(partpix.animate(parts, width, height, palette, animations, ink=ink,
                                                offset=shift, keyline=keyline, **finish), dst,
                                once=play_once)
    art = partpix.compose(parts, width, height, palette, ink=ink, offset=shift, keyline=keyline,
                          **finish)
    return _write(art, dst)


@mcp.tool()
def make_rpg_character(
    output: str,
    race: str = "human",
    gender: str = "male",
    role: str = "villager",
    view: str = "front",
    hair: str = "",
    hair_color: str = "auburn",
    skin: str = "",
    cloth: str = "",
    eyes: str = "blue",
    beard: bool | None = None,
    include_parts: bool = False,
    overwrite: bool = False,
    proportions: str = "chibi",
    animate: bool = False,
) -> dict[str, Any]:
    """Make a finished RPG character, original art in layers, chibi or tall.

    Race changes the silhouette (ears, build, height, tusks, beard, tail), gender the
    shoulders, waist and default hair, class the clothes and what is held. The same options
    with view "front", "side" (facing right) and "back" give one consistent character; flip
    the side view for left. Build a whole party or village by changing the options.

    With `animate` the file has two tags: "idle" (breathing, one blink) and "walk" (6 frames,
    feet and arms alternating), starting from the same figure. Make front, side and back
    for a character that walks in four directions.

    To go beyond the kit (another race, armour, a scar, an unusual weapon), call it with
    include_parts=True, edit the returned parts and palette, and build them with
    `compose_sprite_parts`. For monsters, write parts with `compose_sprite_parts`; see the
    MasterSkill guide `references/characters.md`.

    Args:
        output: Destination .aseprite path (no-clobber unless overwrite).
        race: human, elf, dwarf, orc, halfling or catfolk.
        gender: male or female.
        role: warrior, mage, rogue, ranger, cleric or villager.
        view: front, side or back.
        hair: short, long, ponytail, spiky, curly or bald; empty for the race's usual.
        hair_color: auburn, blond, brown, black, silver, red, blue, green, violet or white.
        skin: pale, fair, tan, ruddy, brown, deep, green, grey, blue or fur; empty for
            the race's usual.
        cloth: teal, crimson, forest, violet, royal, slate, leather, ivory, gold or black;
            empty for the class's usual.
        eyes: blue, green, amber, violet, red, brown or grey.
        beard: Force a beard on or off; by default male dwarves have one.
        include_parts: Also return the parts and palette used, to edit and recompose.
        overwrite: Replace `output` if it exists.
        proportions: chibi (about 2 heads, 40 x 52 canvas) or tall (about 3.5 heads,
            48 x 68 canvas). Use one of the two for a whole game.
        animate: Write idle and walk frames instead of a single one. With include_parts the
            result also carries `animations`, to edit and pass to `compose_sprite_parts`.
    """
    dst = ensure_output_path(output, overwrite=overwrite)
    parts, palette = charkit.build(race, gender, role, view, hair, hair_color, skin, cloth, eyes, beard,
                                   proportions, rig=animate)
    width, height = charkit.canvas(proportions)
    animations = None
    if animate:
        animations = charkit_anim.animations(parts, view, role)
        result = _write_animation(partpix.animate(parts, width, height, palette, animations,
                                                  ink=charkit.INK), dst)
    else:
        result = _write(partpix.compose(parts, width, height, palette, ink=charkit.INK), dst)
    if include_parts:
        if animations:
            result["animations"] = animations
        result["parts"] = parts
        result["parts_palette"] = palette
        result["ink"] = charkit.INK
    return result


@mcp.tool()
def image_to_pixel_art(
    source: str,
    output: str,
    width: int,
    height: int,
    colors: int = 20,
    palette: list[str] | None = None,
    supersample: int = 8,
    remove_background: bool = True,
    outline: str = "outer",
    outline_strength: float = 0.62,
    ink: str = "#241a2e",
    detail: float = 0.4,
    cleanup: bool = True,
    seed: int = 0,
    shade: float = 0.0,
    light: str = "top-left",
    volume: float = 0.0,
    max_colors: int = 0,
    volume_style: str = "round",
    overwrite: bool = False,
) -> dict[str, Any]:
    """Turn a picture file (PNG/JPG/BMP) into true pixel art: a layered .aseprite.

    The same reduction as `svg_to_pixel_art` for art that already exists as pixels: a
    high-resolution render, a photo-like study, an export from another program. The picture
    is fitted inside the canvas without distortion and centred. A flat background (the
    colour the border is mostly made of) is made transparent when `remove_background` is
    true and the picture has no transparency of its own.

    To redraw a subject yourself instead, use `svg_to_pixel_art`; to clean a sprite that is
    already pixel art, use `quantize_palette` and `remove_stray_pixels`.

    Args:
        source: Input image inside the workspace.
        output: Destination .aseprite path (no-clobber unless overwrite).
        width: Final canvas width in pixels, 4 to 256.
        height: Final canvas height in pixels, 4 to 256.
        colors: Palette size to derive, 2 to 64 (default 20). Ignored when `palette` is given.
        palette: Fixed palette as "#RRGGBB" strings (up to 64).
        supersample: Source pixels per output pixel on each axis, 1 to 16 (default 8).
        remove_background: Make a flat border-coloured background transparent (default True).
        outline: "outer" adds a keyline around the figure (default); "parts" also draws a
            dark line on each layer where a layer above it ends, so arms, head and torso read
            as separate masses; "none" adds nothing.
        outline_strength: How far the keyline colour moves toward `ink`, 0 to 1.
        ink: Keyline colour the edge colours darken toward.
        detail: 0 to 1; how strongly a small, different colour beats the block's majority.
        cleanup: Absorb isolated near-duplicate pixels (default True).
        seed: Palette derivation seed.
        shade: 0 to 1 (default 0 = off); see `svg_to_pixel_art`.
        light: top-left (default), top, top-right, left or right.
        volume: 0 to 1 (default 0 = off); see `svg_to_pixel_art`.
        max_colors: 0 (default) or 2 to 64; see `svg_to_pixel_art`.
        volume_style: "round" (default) or "cel"; see `svg_to_pixel_art`.
        overwrite: Replace `output` if it exists.
    """
    src = resolve_path(source)
    if not src.is_file():
        raise AsepriteError(f"No such image: {src}")
    check_image_dimensions(str(src))
    dst = ensure_output_path(output, overwrite=overwrite)
    opts = _options(colors, palette, outline, outline_strength, ink, detail, cleanup, seed,
                    shade, light, volume, max_colors, volume_style)
    art = vectorpix.pixelize_png(src.read_bytes(), int(width), int(height),
                                 supersample=int(supersample), remove_background=bool(remove_background),
                                 **opts)
    return _write(art, dst)


def _rendered_frame(src: Path, frame: int) -> Image.Image:
    head = asefile.read_header(src)
    if head is not None and not 1 <= frame <= head.frames:
        raise ValidationFailed(f"frame {frame} does not exist; the sprite has {head.frames} frame(s)")
    fd, out = tempfile.mkstemp(suffix=".png", prefix="asemcp_cmp_", dir=scratch_folder())
    os.close(fd)
    try:
        run_cli([str(src), "--frame-range", f"{frame - 1},{frame - 1}", "--save-as", out])
        return Image.open(io.BytesIO(Path(out).read_bytes())).convert("RGBA")
    finally:
        with contextlib.suppress(OSError):
            os.unlink(out)


def _count_colors(im: Image.Image) -> int:
    arr = np.asarray(im.convert("RGBA")).reshape(-1, 4)
    solid = arr[arr[:, 3] > 0][:, :3]
    return len(np.unique(solid, axis=0)) if len(solid) else 0


@mcp.tool()
def compare_with_reference(
    filename: str,
    reference: str,
    frame: int = 1,
    reference_box: list[int] | None = None,
    height: int = 384,
    background: str = "#e9e9ee",
) -> McpImage:
    """Show a sprite and a reference image side by side at the same displayed height.

    Both are enlarged with nearest-neighbour, so each one's pixel structure stays visible,
    and the subjects are the same height on screen. That is the check that decides whether
    art holds up: compare silhouette, how much of the interior is drawn versus left flat,
    outline treatment, colour count and how a small face or hand reads. It shows; it does
    not judge, and no measurement replaces looking.

    Writes no file. The reference is a file inside the workspace, which is where tracing and
    comparison material belongs; it is never copied anywhere.

    Args:
        filename: The .aseprite sprite.
        reference: An image file (png/jpg/...) to compare against.
        frame: Sprite frame, 1-based.
        reference_box: [x, y, width, height] crop of the reference, for a sheet that holds
            several subjects: compare one at a time.
        height: Displayed height of both subjects in pixels (64 to 1024, default 384).
        background: Panel colour, "#RRGGBB".
    """
    if not 64 <= int(height) <= 1024:
        raise ValidationFailed("height must be 64..1024")
    src = resolve_path(filename)
    if not src.exists():
        raise AsepriteError(f"No such sprite: {src}")
    ref_path = resolve_path(reference)
    if not ref_path.is_file():
        raise AsepriteError(f"No such reference image: {ref_path}")
    check_image_dimensions(str(ref_path))
    sprite = _rendered_frame(src, int(frame))
    try:
        ref = Image.open(ref_path).convert("RGBA")
    except (OSError, ValueError) as exc:
        raise ValidationFailed(f"the reference is not a readable image: {exc}") from exc
    if reference_box is not None:
        if len(reference_box) != 4 or any(not isinstance(v, int) for v in reference_box):
            raise ValidationFailed("reference_box must be [x, y, width, height] integers")
        x, y, w, h = reference_box
        if w < 1 or h < 1 or x < 0 or y < 0 or x + w > ref.width or y + h > ref.height:
            raise ValidationFailed(f"reference_box {reference_box} is outside the {ref.size} image")
        ref = ref.crop((x, y, x + w, y + h))
    bg = vectorpix.parse_hex(background)
    target = int(height)
    panels = []
    for label, im in (("sprite", sprite), ("reference", ref)):
        box = im.getbbox() if im.getchannel("A").getextrema()[0] < 255 else (0, 0, *im.size)
        im = im.crop(box) if box else im
        k = target / im.height
        shown = im.resize((max(1, round(im.width * k)), target), Image.Resampling.NEAREST)
        panel = Image.new("RGBA", (shown.width + 20, target + 44), (*bg, 255))
        panel.alpha_composite(shown, (10, 34))
        ImageDraw.Draw(panel).text((10, 10), f"{label}  {im.width}x{im.height}px  "
                                   f"{_count_colors(im)} colours  x{k:.1f}", fill=(30, 30, 40, 255))
        panels.append(panel)
    sheet = Image.new("RGBA", (sum(p.width for p in panels) + 12, panels[0].height), (*bg, 255))
    sheet.alpha_composite(panels[0], (0, 0))
    sheet.alpha_composite(panels[1], (panels[0].width + 12, 0))
    buf = io.BytesIO()
    sheet.convert("RGB").save(buf, format="PNG")
    return McpImage(data=buf.getvalue(), format="png")
