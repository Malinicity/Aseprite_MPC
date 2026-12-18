"""Sprites built from hand-placed parts at their final size.

A small game sprite (16 to 64 px) reads well when every pixel is chosen and each mass is
closed by a 1 px line. This module composes such parts: character maps, filled polygons,
thick line segments and loose dots, painted in order, each part drawing its line over
whatever is under it. A part can carry planes of light and shade clipped to its own shape,
and a grain of scattered pixels for stone, hide or cloth. With `keyline` the dark line goes
around the whole figure and inner lines only where one mass covers another, so they can be
drawn in a dark tone of the material instead of black.
Parts that share a name land in the same layer, so a sprite arrives already split
into the pieces an animator moves (legs, torso, head, weapon). `animate` builds frames
from the same part list by moving or hiding those named groups, rigidly, so grain and
planes travel with their part instead of shimmering. Pure: no Aseprite.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from PIL import Image, ImageDraw

from .errors import ValidationFailed
from .vectorpix import PixelArt, Pixels, parse_hex

MIN_SIDE, MAX_SIDE = 4, 256
MAX_PARTS = 500
MAX_PALETTE = 64
MAX_POINTS = 64
MAX_OFFSET = 256
TRANSPARENT = "."
INK_KEY = "k"
MAX_PLANES = 32
MAX_TAGS = 16
MAX_FRAMES = 128
MAX_SHIFT = 64
FRAME_MS = 120
_KINDS = ("rows", "poly", "line", "dots")
_SHAPE_KEYS = {"x", "y", "rows", "poly", "line", "dots", "color", "width"}
_KEYS = _SHAPE_KEYS | {"name", "outline", "planes", "grain"}


def _int(value: Any, what: str, low: int = -MAX_OFFSET, high: int = MAX_OFFSET * 2) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        raise ValidationFailed(f"{what} must be an integer from {low} to {high}")
    return value


def _points(value: Any, what: str, sizes: tuple[int, ...]) -> list[list[int]]:
    if not isinstance(value, list) or not value or len(value) > MAX_POINTS * 8:
        raise ValidationFailed(f"{what} must be a non-empty list of coordinates")
    out = []
    for item in value:
        if not isinstance(item, list) or len(item) not in sizes:
            raise ValidationFailed(f"each entry of {what} must have {' or '.join(map(str, sizes))} numbers")
        out.append([_int(v, what) for v in item])
    return out


def _colour_key(part: dict, palette: dict[str, tuple[int, int, int]], label: str) -> str:
    key = part.get("color")
    if not isinstance(key, str) or key not in palette:
        raise ValidationFailed(f"{label} needs 'color', one of the palette keys")
    return key


def _fill(cells: dict, key: str, width: int, height: int, paint) -> None:
    """Add to `cells` the pixels `paint` draws on a mask with room around the canvas."""
    pad = MAX_OFFSET
    mask = Image.new("1", (width + 2 * pad, height + 2 * pad))
    paint(ImageDraw.Draw(mask), pad)
    box = mask.getbbox()
    if box:
        for my in range(box[1], box[3]):
            for mx in range(box[0], box[2]):
                if mask.getpixel((mx, my)):
                    cells[(mx - pad, my - pad)] = key


def _planes(part: dict, cells: dict, palette: dict, label: str, width: int, height: int) -> None:
    """Repaint areas of a part with other tones, never outside the part itself."""
    planes = part.get("planes", [])
    if not isinstance(planes, list) or len(planes) > MAX_PLANES:
        raise ValidationFailed(f"{label} planes must be a list of up to {MAX_PLANES} shapes")
    x, y = part.get("x", 0), part.get("y", 0)
    for number, plane in enumerate(planes):
        where = f"{label} plane {number}"
        if not isinstance(plane, dict) or set(plane) - _SHAPE_KEYS:
            raise ValidationFailed(f"{where} takes only {sorted(_SHAPE_KEYS)}")
        shape = dict(plane)
        shape["x"] = x + _int(plane.get("x", 0), f"{where} x")
        shape["y"] = y + _int(plane.get("y", 0), f"{where} y")
        painted, _ = _cells(shape, palette, where, width, height)
        cells.update({k: v for k, v in painted.items() if k in cells})


def _grain(part: dict, cells: dict, palette: dict, label: str) -> None:
    """Scatter single pixels of one tone, about one in `every`, never two side by side."""
    grains = part.get("grain", [])
    grains = [grains] if isinstance(grains, dict) else grains
    if not isinstance(grains, list) or len(grains) > MAX_PLANES:
        raise ValidationFailed(f"{label} grain must be an object or a list of them")
    for grain in grains:
        if not isinstance(grain, dict) or set(grain) - {"color", "on", "every", "seed"}:
            raise ValidationFailed(f"{label} grain takes only color, on, every and seed")
        key = _colour_key(grain, palette, f"{label} grain")
        every = _int(grain.get("every", 8), f"{label} grain every", 2, 256)
        seed = _int(grain.get("seed", 0), f"{label} grain seed", 0, 512)
        on = grain.get("on")
        if on is not None and (not isinstance(on, list) or not all(c in palette for c in on)):
            raise ValidationFailed(f"{label} grain on must list palette keys")
        placed: set[tuple[int, int]] = set()
        for x, y in sorted(cells, key=lambda c: (c[1], c[0])):
            if on is not None and cells[(x, y)] not in on:
                continue
            # a fixed integer hash: the same part always grains the same way
            h = ((x + 1) * 374761393 + (y + 1) * 668265263 + (seed + 1) * 2246822519) & 0xFFFFFFFF
            h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
            near = {(x - 1, y), (x, y - 1), (x - 1, y - 1), (x + 1, y - 1)}
            if (h >> 16) % every == 0 and not near & placed:
                placed.add((x, y))
        for k in placed:
            cells[k] = key


def _cells(part: dict, palette: dict[str, tuple[int, int, int]], label: str,
           width: int, height: int) -> tuple[dict[tuple[int, int], str], bool]:
    """The pixels of one shape (relative to the canvas, before the offset) and whether it is
    outlined by default."""
    kinds = [k for k in _KINDS if k in part]
    if len(kinds) != 1:
        raise ValidationFailed(f"{label} needs exactly one of {', '.join(_KINDS)}")
    x = _int(part.get("x", 0), f"{label} x")
    y = _int(part.get("y", 0), f"{label} y")
    cells: dict[tuple[int, int], str] = {}
    if kinds[0] == "rows":
        rows = part["rows"]
        if (not isinstance(rows, list) or not rows or len(rows) > MAX_SIDE
                or not all(isinstance(r, str) and len(r) <= MAX_SIDE for r in rows)):
            raise ValidationFailed(f"{label} rows must be 1 to {MAX_SIDE} strings")
        unknown = sorted({c for r in rows for c in r if c != TRANSPARENT and c not in palette})
        if unknown:
            raise ValidationFailed(f"{label} uses characters with no palette entry: {unknown}")
        for j, row in enumerate(rows):
            for i, c in enumerate(row):
                if c != TRANSPARENT:
                    cells[(x + i, y + j)] = c
        return cells, True
    key = _colour_key(part, palette, label)
    if kinds[0] == "poly":
        points = _points(part["poly"], f"{label} poly", (2,))
        if len(points) < 3 or len(points) > MAX_POINTS:
            raise ValidationFailed(f"{label} poly needs 3 to {MAX_POINTS} points")
        flat = [(x + px, y + py) for px, py in points]
        _fill(cells, key, width, height, lambda draw, pad: draw.polygon(
            [(px + pad, py + pad) for px, py in flat], fill=1, outline=1))
        return cells, True
    if kinds[0] == "line":
        points = _points(part["line"], f"{label} line", (2,))
        if len(points) < 2 or len(points) > MAX_POINTS:
            raise ValidationFailed(f"{label} line needs 2 to {MAX_POINTS} points")
        thick = _int(part.get("width", 1), f"{label} width", 1, 16)
        flat = [(x + px, y + py) for px, py in points]
        _fill(cells, key, width, height, lambda draw, pad: draw.line(
            [(px + pad, py + pad) for px, py in flat], fill=1, width=thick))
        return cells, True
    for dot in _points(part["dots"], f"{label} dots", (2, 4)):
        dx, dy = dot[0], dot[1]
        w, h = (dot[2], dot[3]) if len(dot) == 4 else (1, 1)
        if not 1 <= w <= MAX_SIDE or not 1 <= h <= MAX_SIDE:
            raise ValidationFailed(f"{label} dot size must be 1 to {MAX_SIDE}")
        for j in range(h):
            for i in range(w):
                cells[(x + dx + i, y + dy + j)] = key
    return cells, False


def _group_names(parts: list) -> list[str]:
    """The group of each part: its own `name`, or the one of the part before it."""
    names: list[str] = []
    for index, part in enumerate(parts):
        if not isinstance(part, dict):
            raise ValidationFailed(f"part {index}: each part is an object")
        name = part.get("name", names[-1] if names else "art")
        if not isinstance(name, str) or not 0 < len(name) <= 64 or not name.isprintable():
            raise ValidationFailed(f"part {index} name must be 1 to 64 printable characters")
        names.append(name)
    return names


def compose(parts: list[dict], width: int, height: int, palette: dict[str, str], *,
            ink: str = "#140a12", offset: tuple[int, int] = (0, 0), keyline: bool = False,
            shifts: list[tuple[int, int] | None] | None = None) -> PixelArt:
    """Paint `parts` in order onto a width x height canvas. See the tool for the part format.

    `shifts` gives one [dx, dy] per part, applied to its finished pixels, or None to leave
    the part out."""
    for side in (width, height):
        _int(side, "width and height", MIN_SIDE, MAX_SIDE)
    if not isinstance(palette, dict) or not palette or len(palette) > MAX_PALETTE:
        raise ValidationFailed(f"palette must map 1 to {MAX_PALETTE} characters to colours")
    colours: dict[str, tuple[int, int, int]] = {INK_KEY: parse_hex(ink)}
    for key, value in palette.items():
        if not isinstance(key, str) or len(key) != 1 or key == TRANSPARENT:
            raise ValidationFailed("palette keys are single characters other than '.'")
        colours[key] = parse_hex(value)
    if not isinstance(parts, list) or not parts or len(parts) > MAX_PARTS:
        raise ValidationFailed(f"parts must be a list of 1 to {MAX_PARTS} objects")
    if len(offset) != 2:
        raise ValidationFailed("offset is [x, y]")
    ox, oy = _int(offset[0], "offset"), _int(offset[1], "offset")
    if not isinstance(keyline, bool):
        raise ValidationFailed("keyline must be true or false")
    covered: set[tuple[int, int]] = set()

    groups = _group_names(parts)
    layers: dict[str, Pixels] = {}
    current, name_now = None, None
    counts: dict[str, int] = {}
    clipped = 0
    for index, part in enumerate(parts):
        label = f"part {index}"
        if not isinstance(part, dict) or set(part) - _KEYS:
            unknown = sorted(set(part) - _KEYS) if isinstance(part, dict) else part
            raise ValidationFailed(f"{label}: unknown keys {unknown}; allowed: {sorted(_KEYS)}")
        cells, outlined = _cells(part, colours, label, width, height)
        _planes(part, cells, colours, label, width, height)
        _grain(part, cells, colours, label)
        line = part.get("outline", outlined)
        if line is True:
            line = INK_KEY
        elif line is not False and not (isinstance(line, str) and line in colours):
            raise ValidationFailed(f"{label} outline must be true, false or a palette key")
        name = groups[index]
        if name != name_now:
            # parts are painted in order: a name that comes back later is a new layer on top
            counts[name] = counts.get(name, 0) + 1
            current = name if counts[name] == 1 else f"{name}-{counts[name]}"
            name_now = name
            layers.setdefault(current, {})
        shift = (0, 0) if shifts is None else shifts[index]
        if shift is None:
            continue
        dx, dy = ox + shift[0], oy + shift[1]
        placed = {(cx + dx, cy + dy): key for (cx, cy), key in cells.items()}
        inside = {k: v for k, v in placed.items() if 0 <= k[0] < width and 0 <= k[1] < height}
        clipped += len(placed) - len(inside)
        pixels = layers[current]
        if line:
            for cx, cy in inside:
                for n in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
                    if n in placed or (keyline and n not in covered):
                        continue                  # with a keyline the outside is drawn last
                    if 0 <= n[0] < width and 0 <= n[1] < height:
                        pixels[n] = colours[line]
                        covered.add(n)
                    else:
                        clipped += 1
        for k, key in inside.items():
            pixels[k] = colours[key]
        covered.update(inside)

    layers = {n: px for n, px in layers.items() if px}
    if not layers:
        raise ValidationFailed("every part falls outside the canvas")
    if keyline:
        ring: Pixels = {}
        for cx, cy in covered:
            for n in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
                if n not in covered:
                    if 0 <= n[0] < width and 0 <= n[1] < height:
                        ring[n] = colours[INK_KEY]
                    else:
                        clipped += 1
        layers["keyline"] = ring
    art = PixelArt(width=width, height=height, layers=layers)
    art.palette = sorted({c for px in layers.values() for c in px.values()})
    warnings = []
    if clipped:
        warnings.append(f"{clipped} pixels fall outside the canvas and were cut; "
                        "make the canvas larger or change 'offset'")
    art.stats = {"parts": len(parts), "layers": list(layers), "colors_used": len(art.palette),
                 "clipped_pixels": clipped, "warnings": warnings}
    return art


@dataclass
class Animation:
    """Frames of one sprite: the layers they share, each frame's duration in ms and pixels,
    and the tags as (name, first frame, last frame), 1-based."""

    layers: list[str]
    frames: list[tuple[int, PixelArt]]
    tags: list[tuple[str, int, int]]
    clipped: int


def _frame_shifts(frame: Any, groups: list[str], where: str) -> tuple[int, list[tuple[int, int] | None]]:
    if not isinstance(frame, dict) or set(frame) - {"move", "hide", "duration"}:
        raise ValidationFailed(f"{where} takes only move, hide and duration")
    duration = _int(frame.get("duration", FRAME_MS), f"{where} duration", 20, 10_000)
    move, hide = frame.get("move", {}), frame.get("hide", [])
    if not isinstance(move, dict) or not isinstance(hide, list):
        raise ValidationFailed(f"{where}: move is an object of group to [dx, dy], hide a list of groups")
    unknown = sorted({str(n) for n in [*move, *hide] if n not in groups})
    if unknown:
        raise ValidationFailed(f"{where} names no part group {unknown}; groups: {sorted(set(groups))}")
    offsets = {}
    for name, step in move.items():
        if not isinstance(step, list) or len(step) != 2:
            raise ValidationFailed(f"{where} move of '{name}' is [dx, dy]")
        offsets[name] = tuple(_int(v, f"{where} move", -MAX_SHIFT, MAX_SHIFT) for v in step)
    return duration, [None if n in hide else offsets.get(n, (0, 0)) for n in groups]


def animate(parts: list[dict], width: int, height: int, palette: dict[str, str],
            animations: dict[str, list[dict]], *, ink: str = "#140a12",
            offset: tuple[int, int] = (0, 0), keyline: bool = False) -> Animation:
    """One frame per entry of each animation, the parts moved or hidden by group."""
    if not isinstance(parts, list) or not parts or len(parts) > MAX_PARTS:
        raise ValidationFailed(f"parts must be a list of 1 to {MAX_PARTS} objects")
    if not isinstance(animations, dict) or not 0 < len(animations) <= MAX_TAGS:
        raise ValidationFailed(f"animations must map 1 to {MAX_TAGS} tag names to lists of frames")
    groups = _group_names(parts)
    plan: list[tuple[int, list]] = []
    tags: list[tuple[str, int, int]] = []
    for tag, frames in animations.items():
        if not isinstance(tag, str) or not 0 < len(tag) <= 64 or not tag.isprintable():
            raise ValidationFailed("animation names are 1 to 64 printable characters")
        if not isinstance(frames, list) or not frames:
            raise ValidationFailed(f"animation '{tag}' needs a list of at least one frame")
        first = len(plan) + 1
        if first - 1 + len(frames) > MAX_FRAMES:
            raise ValidationFailed(f"at most {MAX_FRAMES} frames in all")
        plan += [_frame_shifts(f, groups, f"'{tag}' frame {i}") for i, f in enumerate(frames, 1)]
        tags.append((tag, first, len(plan)))
    built = [(ms, compose(parts, width, height, palette, ink=ink, offset=offset,
                          keyline=keyline, shifts=shifts)) for ms, shifts in plan]
    # every frame shares the layers of the whole figure, in painting order
    counts: dict[str, int] = {}
    order: list[str] = []
    previous = None
    for name in groups:
        if name != previous:
            counts[name] = counts.get(name, 0) + 1
            order.append(name if counts[name] == 1 else f"{name}-{counts[name]}")
            previous = name
    if keyline:
        order.append("keyline")
    used = [n for n in dict.fromkeys(order) if any(n in art.layers for _, art in built)]
    return Animation(layers=used, frames=built, tags=tags,
                     clipped=sum(art.stats["clipped_pixels"] for _, art in built))
