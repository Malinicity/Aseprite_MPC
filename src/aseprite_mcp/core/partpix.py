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
planes travel with their part instead of shimmering. `materials` grow a hue-shifted ramp per
material, `outline_style="material"` tints the line on the lit side, and `contact_shadow`
darkens what lies just under a part. Pure: no Aseprite.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any

from PIL import Image, ImageDraw

from . import finish, ramps, surface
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
MAX_MOTIF_SIDE = 16
MAX_TAGS = 16
MAX_FRAMES = 128
MAX_SHIFT = 64
FRAME_MS = 120
OUTLINE_STYLES = ("ink", "material")
MAX_TONES = 8
MAX_STRANDS = 8
_KINDS = ("rows", "poly", "line", "dots", "limb")
_SHAPE_KEYS = {"x", "y", "rows", "poly", "line", "dots", "color", "width"}
_KEYS = _SHAPE_KEYS | {"name", "outline", "planes", "strands", "grain", "limb", "widths", "surface"}


@dataclass
class Materials:
    """Colour of every material key, the line colour it takes, and the key one tone darker."""

    colours: dict[str, tuple[int, int, int]] = field(default_factory=dict)
    lines: dict[str, tuple[int, int, int]] = field(default_factory=dict)
    darker: dict[str, str] = field(default_factory=dict)
    ramp: dict[str, str] = field(default_factory=dict)   # key: all the keys of its material


def _line_tone(colour: tuple[int, int, int]) -> tuple[int, int, int]:
    """A near-black that keeps the hue of `colour`, for the lit side of an outline."""
    light, a, b = ramps.to_oklab(colour)
    # a dark yellow reads as olive, so warm colours lean to red as they darken
    return ramps.from_oklab((min(0.28, light), a * 0.55 + max(0.0, b) * 0.2, b * (0.3 if b > 0 else 0.6)))


def _ramp(base: tuple[int, int, int], steps: int) -> list[tuple[int, int, int]]:
    """`steps` tones, darkest first, with `base` a little above the middle: shadows fall far and
    turn cold, lights rise less and turn warm."""
    light, a, b = ramps.to_oklab(base)
    middle = steps // 2
    low, high = max(0.2, light * 0.45), min(0.96, light + 0.12 + 0.45 * (1 - light) * light)
    out = []
    for i in range(steps):
        if i < middle:
            t = (middle - i) / middle
            out.append(ramps.from_oklab((light + (min(low, light) - light) * t,
                                         a * (1 - 0.3 * t) + 0.008 * t, b * (1 - 0.3 * t) - 0.022 * t)))
        elif i == middle:
            out.append(base)
        else:
            t = (i - middle) / (steps - 1 - middle)
            out.append(ramps.from_oklab((light + (max(high, light) - light) * t,
                                         a * (1 - 0.35 * t) + 0.004 * t, b * (1 - 0.35 * t) + 0.03 * t)))
    return out


def material_colours(materials: Any) -> Materials:
    """Read {"keys dark to light": base colour or list of colours}."""
    if not isinstance(materials, dict) or not materials:
        raise ValidationFailed("materials must map a string of keys, dark to light, to a base colour")
    table = Materials()
    for keys, value in materials.items():
        if (not isinstance(keys, str) or not 1 < len(keys) <= MAX_TONES or len(set(keys)) != len(keys)
                or TRANSPARENT in keys or INK_KEY in keys or any(k in table.colours for k in keys)):
            raise ValidationFailed(f"material {keys!r}: 2 to {MAX_TONES} different characters, dark to "
                                   f"light, none of them '.', '{INK_KEY}' or used by another material")
        if isinstance(value, str):
            tones = _ramp(parse_hex(value), len(keys))
        elif isinstance(value, list) and len(value) == len(keys):
            tones = [parse_hex(c) for c in value]
        else:
            raise ValidationFailed(f"material {keys!r} needs one base colour or {len(keys)} colours")
        line = _line_tone(tones[len(tones) // 2])
        for i, (key, tone) in enumerate(zip(keys, tones, strict=True)):
            table.colours[key] = tone
            table.lines[key] = line
            table.darker[key] = keys[max(0, i - 1)]
            table.ramp[key] = keys
    return table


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


def _planes(part: dict, cells: dict, palette: dict, label: str, width: int, height: int,
            ramp: dict[str, str]) -> None:
    """Repaint areas of a part with other tones, never outside the part itself: a palette key,
    or `shift` steps along the ramp of whatever material is there."""
    planes = part.get("planes", [])
    if not isinstance(planes, list) or len(planes) > MAX_PLANES:
        raise ValidationFailed(f"{label} planes must be a list of up to {MAX_PLANES} shapes")
    x, y = part.get("x", 0), part.get("y", 0)
    for number, plane in enumerate(planes):
        where = f"{label} plane {number}"
        if not isinstance(plane, dict) or set(plane) - _SHAPE_KEYS - {"shift"}:
            raise ValidationFailed(f"{where} takes only {sorted(_SHAPE_KEYS | {'shift'})}")
        shape = dict(plane)
        steps = None
        if "shift" in plane:
            steps = _int(shape.pop("shift"), f"{where} shift", -MAX_TONES, MAX_TONES)
            if "color" in plane or "rows" in plane or not ramp:
                raise ValidationFailed(f"{where}: shift goes on a poly, line or dots with no color, "
                                       "and needs materials")
            shape["color"] = INK_KEY
        shape["x"] = x + _int(plane.get("x", 0), f"{where} x")
        shape["y"] = y + _int(plane.get("y", 0), f"{where} y")
        painted, _ = _cells(shape, palette, where, width, height)
        if steps is None:
            cells.update({k: v for k, v in painted.items() if k in cells})
            continue
        for at in painted:
            keys = ramp.get(cells.get(at, ""))
            if keys:
                cells[at] = keys[min(len(keys) - 1, max(0, keys.index(cells[at]) + steps))]


def _surface(part: dict, cells: dict, label: str, ramp: dict[str, str], along: dict | None) -> None:
    """Work a mass as its material: facets, cords, locks, scales or leaves, lit from one side."""
    spec = part.get("surface")
    if spec is None:
        return
    known = {"kind", "size", "seed", "bevel", "flow", "tone", "contrast"}
    if not isinstance(spec, dict) or set(spec) - known:
        raise ValidationFailed(f"{label} surface takes only kind, size, seed, bevel, flow, tone and contrast")
    size = _int(spec.get("size", 6), f"{label} surface size", 2, 32)
    seed = _int(spec.get("seed", 0), f"{label} surface seed", 0, 512)
    bevel = _int(spec.get("bevel", 4), f"{label} surface bevel", 1, 24)
    tone = _int(spec.get("tone", 0), f"{label} surface tone", -MAX_TONES, MAX_TONES)
    contrast = _int(spec.get("contrast", 100), f"{label} surface contrast", 20, 250) / 100
    flow = _points([spec.get("flow", [0, 1])], f"{label} surface flow", (2,))[0]
    mass = {at for at, c in cells.items() if c in ramp}
    if not mass:
        raise ValidationFailed(f"{label} surface needs a part drawn with the keys of a material")
    light = surface.levels(mass, spec.get("kind"), size=size, seed=seed, bevel=bevel,
                           flow=(flow[0], flow[1]), along=along)
    for at, level in light.items():
        keys = ramp[cells[at]]
        # the tone the part was drawn in is its middle: a far limb drawn darker stays darker
        middle = keys.index(cells[at]) + tone
        step = round(middle + (level - 0.5) * contrast * (len(keys) - 1) * 1.15)
        cells[at] = keys[min(len(keys) - 1, max(0, step))]


def _limb(part: dict, label: str) -> dict[tuple[int, int], tuple[float, float]]:
    points = _points(part["limb"], f"{label} limb", (2,))
    if not 2 <= len(points) <= MAX_POINTS:
        raise ValidationFailed(f"{label} limb needs 2 to {MAX_POINTS} points")
    widths = part.get("widths", [4, 2])
    if (not isinstance(widths, list) or not 1 <= len(widths) <= MAX_POINTS
            or not all(isinstance(w, (int, float)) and not isinstance(w, bool) and 1 <= w <= 48
                       for w in widths)):
        raise ValidationFailed(f"{label} widths must list 1 to {MAX_POINTS} numbers from 1 to 48")
    x, y = _int(part.get("x", 0), f"{label} x"), _int(part.get("y", 0), f"{label} y")
    return surface.limb([[x + i, y + j] for i, j in points], [float(w) for w in widths])


def _strands(part: dict, cells: dict, label: str, ramp: dict[str, str]) -> None:
    """Regroup the tones of a material into locks or folds that run away from a point.

    The light stays where it was drawn (the tone is averaged with its neighbours first), so
    loose alternating pixels, which read as knitting, become long clusters."""
    groups = part.get("strands", [])
    groups = [groups] if isinstance(groups, dict) else groups
    if not isinstance(groups, list) or len(groups) > MAX_STRANDS:
        raise ValidationFailed(f"{label} strands must be an object or a list of up to {MAX_STRANDS}")
    x, y = part.get("x", 0), part.get("y", 0)
    for group in groups:
        if not isinstance(group, dict) or set(group) - {"on", "from", "width", "depth", "seed"}:
            raise ValidationFailed(f"{label} strands take only on, from, width, depth and seed")
        keys = ramp.get(group.get("on")) if isinstance(group.get("on"), str) else None
        if keys is None:
            raise ValidationFailed(f"{label} strands 'on' is any key of the material to comb")
        origin = _points([group.get("from")], f"{label} strands from", (2,))[0]
        wide = _int(group.get("width", 2), f"{label} strands width", 1, 16)
        depth = _int(group.get("depth", 2), f"{label} strands depth", 1, MAX_TONES)
        seed = _int(group.get("seed", 0), f"{label} strands seed", 0, 512)
        cx, cy = x + origin[0] + 0.5, y + origin[1] + 0.5
        tone = {at: keys.index(c) for at, c in cells.items() if c in keys}
        if not tone:
            continue
        reach = sorted(math.hypot(i - cx, j - cy) for i, j in tone)[len(tone) // 2] or 1.0
        combed = {}
        for i, j in tone:
            near = [tone[n] for n in ((i + a, j + b) for a in (-1, 0, 1) for b in (-1, 0, 1)) if n in tone]
            turn = math.atan2(j - cy, i - cx) * reach / wide
            lock = math.floor(turn)
            # light, middle and dark locks take turns; each one ends at its own distance
            wave = (0.5, 0.0, -0.5)[(lock + seed) % 3] * depth
            far = math.hypot(i - cx, j - cy) / reach
            if far > 0.75 + (_hash(lock + 512, 0, seed) % 64) / 64:
                wave = -abs(wave) / 2
            level = round(sum(near) / len(near) + wave)
            combed[(i, j)] = keys[min(len(keys) - 1, max(0, level))]
        cells.update(combed)


def _motif(rows: Any, palette: dict, label: str) -> list[tuple[int, int, str]]:
    """The painted pixels of a grain motif, as (dx, dy, palette key)."""
    if (not isinstance(rows, list) or not 0 < len(rows) <= MAX_MOTIF_SIDE
            or not all(isinstance(r, str) and len(r) <= MAX_MOTIF_SIDE for r in rows)):
        raise ValidationFailed(f"{label} rows must be 1 to {MAX_MOTIF_SIDE} strings "
                               f"of up to {MAX_MOTIF_SIDE} characters")
    pixels = [(i, j, c) for j, row in enumerate(rows) for i, c in enumerate(row) if c != TRANSPARENT]
    if not pixels or any(c not in palette for _, _, c in pixels):
        raise ValidationFailed(f"{label} rows must paint something, with palette keys")
    return pixels


def _stamp(motif: list, cells: dict, on: list | None, every: int, seed: int) -> None:
    """Copy `motif` over the part about once in `every` pixels, whole, and never touching
    another copy."""
    painted: dict[tuple[int, int], str] = {}
    taken: set[tuple[int, int]] = set()
    for x, y in sorted(cells, key=lambda c: (c[1], c[0])):
        if _hash(x, y, seed) % every:
            continue
        copy = {(x + i, y + j): c for i, j, c in motif}
        if any(at not in cells or (on is not None and cells[at] not in on) for at in copy):
            continue
        if any(at in taken for at in copy):
            continue
        painted.update(copy)
        taken.update((px + i, py + j) for px, py in copy for i in (-1, 0, 1) for j in (-1, 0, 1))
    cells.update(painted)


def _hash(x: int, y: int, seed: int) -> int:
    """A fixed integer hash: the same part always grains the same way."""
    h = ((x + 1) * 374761393 + (y + 1) * 668265263 + (seed + 1) * 2246822519) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    return h >> 16


def _grain(part: dict, cells: dict, palette: dict, label: str) -> None:
    """Scatter a texture over a part: single pixels of one tone, about one in `every`, never
    two side by side, or whole copies of a small motif given as `rows`."""
    grains = part.get("grain", [])
    grains = [grains] if isinstance(grains, dict) else grains
    if not isinstance(grains, list) or len(grains) > MAX_PLANES:
        raise ValidationFailed(f"{label} grain must be an object or a list of them")
    for grain in grains:
        if not isinstance(grain, dict) or set(grain) - {"color", "rows", "on", "every", "seed"}:
            raise ValidationFailed(f"{label} grain takes only color or rows, on, every and seed")
        if "rows" in grain and "color" in grain:
            raise ValidationFailed(f"{label} grain takes color or rows, not both")
        motif = _motif(grain["rows"], palette, f"{label} grain") if "rows" in grain else None
        key = None if motif else _colour_key(grain, palette, f"{label} grain")
        every = _int(grain.get("every", 8), f"{label} grain every", 2, 256)
        seed = _int(grain.get("seed", 0), f"{label} grain seed", 0, 512)
        on = grain.get("on")
        if on is not None and (not isinstance(on, list) or not all(c in palette for c in on)):
            raise ValidationFailed(f"{label} grain on must list palette keys")
        if motif:
            _stamp(motif, cells, on, every, seed)
            continue
        placed: set[tuple[int, int]] = set()
        for x, y in sorted(cells, key=lambda c: (c[1], c[0])):
            if on is not None and cells[(x, y)] not in on:
                continue
            near = {(x - 1, y), (x, y - 1), (x - 1, y - 1), (x + 1, y - 1)}
            if _hash(x, y, seed) % every == 0 and not near & placed:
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
    if kinds[0] == "limb":
        return dict.fromkeys(_limb(part, label), key), True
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


FLAT_AREA = 140      # visible pixels of one tone from which a part reads as unfinished


def flat_note(parts: list[int]) -> str:
    named = ", ".join(str(i) for i in parts[:12]) + (", ..." if len(parts) > 12 else "")
    return (f"large parts of a single flat tone look unfinished (part {named}): give them a "
            "`surface`, `planes` or `strands`, or split them into smaller parts")


def compose(parts: list[dict], width: int, height: int, palette: dict[str, str], *,
            ink: str = "#140a12", offset: tuple[int, int] = (0, 0), keyline: bool = False,
            shifts: list[tuple[int, int, int] | None] | None = None,
            materials: dict[str, Any] | None = None, outline_style: str = "ink",
            contact_shadow: bool = False, drawn: list | None = None) -> PixelArt:
    """Paint `parts` in order onto a width x height canvas. See the tool for the part format.

    `shifts` gives one [dx, dy, lean] per part, applied to its finished pixels, or None to
    leave the part out. `lean` slants the part's whole group: its top row stays and its bottom
    row moves by that many pixels. `drawn` keeps the finished cells between frames of one
    figure: pass the same list each time, empty at first."""
    for side in (width, height):
        _int(side, "width and height", MIN_SIDE, MAX_SIDE)
    table = Materials() if materials is None else material_colours(materials)
    if (not isinstance(palette, dict) or not (palette or table.colours)
            or len(palette) + len(table.colours) > MAX_PALETTE):
        raise ValidationFailed(f"palette must map 1 to {MAX_PALETTE} characters to colours "
                               "(materials included)")
    if outline_style not in OUTLINE_STYLES:
        raise ValidationFailed(f"outline_style must be one of {', '.join(OUTLINE_STYLES)}")
    if not isinstance(contact_shadow, bool):
        raise ValidationFailed("contact_shadow must be true or false")
    colours: dict[str, tuple[int, int, int]] = {INK_KEY: parse_hex(ink)}
    for key, value in palette.items():
        if not isinstance(key, str) or len(key) != 1 or key == TRANSPARENT:
            raise ValidationFailed("palette keys are single characters other than '.'")
        if key in table.colours:
            raise ValidationFailed(f"'{key}' is both a palette key and a material key")
        colours[key] = parse_hex(value)
    colours.update(table.colours)
    tinted = outline_style == "material"
    tints = {k: table.lines.get(k) or _line_tone(c) for k, c in colours.items()} if tinted else {}
    top: dict[tuple[int, int], tuple[str, str]] = {}   # what shows at each pixel: layer, key
    if not isinstance(parts, list) or not parts or len(parts) > MAX_PARTS:
        raise ValidationFailed(f"parts must be a list of 1 to {MAX_PARTS} objects")
    if len(offset) != 2:
        raise ValidationFailed("offset is [x, y]")
    ox, oy = _int(offset[0], "offset"), _int(offset[1], "offset")
    if not isinstance(keyline, bool):
        raise ValidationFailed("keyline must be true or false")
    covered: set[tuple[int, int]] = set()
    owner_of: dict[tuple[int, int], int] = {}          # the part that shows at each pixel

    groups = _group_names(parts)
    layers: dict[str, Pixels] = {}
    current, name_now = None, None
    counts: dict[str, int] = {}
    clipped = 0
    drawn = [] if drawn is None else drawn
    for index, part in enumerate(parts if not drawn else []):
        label = f"part {index}"
        if not isinstance(part, dict) or set(part) - _KEYS:
            unknown = sorted(set(part) - _KEYS) if isinstance(part, dict) else part
            raise ValidationFailed(f"{label}: unknown keys {unknown}; allowed: {sorted(_KEYS)}")
        cells, outlined = _cells(part, colours, label, width, height)
        _surface(part, cells, label, table.ramp, _limb(part, label) if "limb" in part else None)
        _strands(part, cells, label, table.ramp)
        _planes(part, cells, colours, label, width, height, table.ramp)
        _grain(part, cells, colours, label)
        drawn.append((cells, outlined))
    rows: dict[str, tuple[int, int]] = {}
    for name, (cells, _line) in zip(groups, drawn, strict=True):
        ys = [y for _x, y in cells]
        if ys:
            lo, hi = rows.get(name, (min(ys), max(ys)))
            rows[name] = (min(lo, *ys), max(hi, *ys))
    for index, part in enumerate(parts):
        label = f"part {index}"
        cells, outlined = drawn[index]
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
        shift = (0, 0, 0) if shifts is None else shifts[index]
        if shift is None:
            continue
        dx, dy = ox + shift[0], oy + shift[1]
        first, last = rows.get(name, (0, 0))
        tall = max(last - first, 1)
        placed = {(cx + dx + (round(shift[2] * (cy - first) / tall) if shift[2] else 0), cy + dy): key
                  for (cx, cy), key in cells.items()}
        inside = {k: v for k, v in placed.items() if 0 <= k[0] < width and 0 <= k[1] < height}
        clipped += len(placed) - len(inside)
        pixels = layers[current]
        if contact_shadow and line:
            for cx, cy in inside:
                under = (cx + 1, cy + 2)
                if under in top and under not in placed:
                    owner, key = top[under]
                    darker = table.darker.get(key, key)
                    if owner != current and layers[owner].get(under) == colours[key]:
                        layers[owner][under] = colours[darker]
        if line:
            outside = set(inside) if keyline else set()
            lit: Pixels = {}
            dark: Pixels = {}
            before = set(covered)
            for cx, cy in inside:
                for n in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
                    if n in placed or (outside and n not in before):
                        continue                  # with a keyline the outside is drawn last
                    if not (0 <= n[0] < width and 0 <= n[1] < height):
                        clipped += 1
                    elif tinted and line == INK_KEY and (n[0] < cx or n[1] < cy):
                        lit[n] = tints[inside[(cx, cy)]]
                    else:
                        dark[n] = colours[line]
            for k, colour in {**lit, **dark}.items():
                pixels[k] = colour
                top.pop(k, None)
                covered.add(k)
        for k, key in inside.items():
            pixels[k] = colours[key]
            top[k] = (current, key)
            owner_of[k] = index
        covered.update(inside)

    seen: dict[int, set[str]] = {}
    sizes: dict[int, int] = {}
    for k, index in owner_of.items():
        if k in top:
            seen.setdefault(index, set()).add(top[k][1])
            sizes[index] = sizes.get(index, 0) + 1
    flat = [i for i in sorted(sizes) if sizes[i] >= FLAT_AREA and len(seen[i]) == 1]
    layers = {n: px for n, px in layers.items() if px}
    if not layers:
        raise ValidationFailed("every part falls outside the canvas")
    if keyline:
        ring: Pixels = {}
        shade: Pixels = {}
        for cx, cy in sorted(covered):  # fixed order: ties must not depend on the offset
            for n in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
                if n not in covered:
                    if not (0 <= n[0] < width and 0 <= n[1] < height):
                        clipped += 1
                    elif tinted and (n[0] < cx or n[1] < cy) and (cx, cy) in top:
                        ring[n] = tints[top[(cx, cy)][1]]
                    else:
                        shade[n] = colours[INK_KEY]
        ring.update(shade)
        layers["keyline"] = ring
    art = PixelArt(width=width, height=height, layers=layers)
    art.palette = sorted({c for px in layers.values() for c in px.values()})
    warnings = []
    if clipped:
        warnings.append(f"{clipped} pixels fall outside the canvas and were cut; "
                        "make the canvas larger or change 'offset'")
    if flat:
        warnings.append(flat_note(flat))
    art.stats = {"flat_parts": flat, "parts": len(parts), "layers": list(layers),
                 "colors_used": len(art.palette),
                 "clipped_pixels": clipped, "warnings": warnings, "finish": finish.report(art.flatten())}
    return art


@dataclass
class Animation:
    """Frames of one sprite: the layers they share, each frame's duration in ms and pixels,
    and the tags as (name, first frame, last frame), 1-based."""

    layers: list[str]
    frames: list[tuple[int, PixelArt]]
    tags: list[tuple[str, int, int]]
    clipped: int


def _frame_shifts(frame: Any, groups: list[str], where: str) -> tuple[int, list[tuple[int, int, int] | None]]:
    if not isinstance(frame, dict) or set(frame) - {"move", "lean", "hide", "duration"}:
        raise ValidationFailed(f"{where} takes only move, lean, hide and duration")
    duration = _int(frame.get("duration", FRAME_MS), f"{where} duration", 20, 10_000)
    move, lean, hide = frame.get("move", {}), frame.get("lean", {}), frame.get("hide", [])
    if not isinstance(move, dict) or not isinstance(lean, dict) or not isinstance(hide, list):
        raise ValidationFailed(f"{where}: move is an object of group to [dx, dy], lean an object of "
                               "group to pixels, hide a list of groups")
    unknown = sorted({str(n) for n in [*move, *lean, *hide] if n not in groups})
    if unknown:
        raise ValidationFailed(f"{where} names no part group {unknown}; groups: {sorted(set(groups))}")
    offsets = {}
    for name, step in move.items():
        if not isinstance(step, list) or len(step) != 2:
            raise ValidationFailed(f"{where} move of '{name}' is [dx, dy]")
        offsets[name] = tuple(_int(v, f"{where} move", -MAX_SHIFT, MAX_SHIFT) for v in step)
    slant = {n: _int(v, f"{where} lean", -MAX_SHIFT, MAX_SHIFT) for n, v in lean.items()}
    return duration, [None if n in hide else (*offsets.get(n, (0, 0)), slant.get(n, 0)) for n in groups]


def animate(parts: list[dict], width: int, height: int, palette: dict[str, str],
            animations: dict[str, list[dict]], *, ink: str = "#140a12",
            offset: tuple[int, int] = (0, 0), keyline: bool = False,
            materials: dict[str, Any] | None = None, outline_style: str = "ink",
            contact_shadow: bool = False) -> Animation:
    """One frame per entry of each animation, the parts moved, leaned or hidden by group."""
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
    drawn: list = []
    built = [(ms, compose(parts, width, height, palette, ink=ink, offset=offset,
                          keyline=keyline, shifts=shifts, materials=materials,
                          outline_style=outline_style, contact_shadow=contact_shadow, drawn=drawn))
             for ms, shifts in plan]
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
