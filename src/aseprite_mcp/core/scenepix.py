"""Terrain autotiles, scene composition and UI panels on a closed palette.

Everything works on plain numpy RGBA arrays (H, W, 4, uint8) so the tool layer only has to
read and write files. It is deterministic: no randomness, the same input gives the same pixels.

Terrain transitions follow one rule at every scale. A terrain is a set of cells; its pixel
shape is the cells' union, pulled in from the cell edge by `inset`, with convex and concave
corners rounded by `rounding`. Inside the shape the outermost pixels take the rim colours
(outside in), the rest takes the terrain texture; just outside it falls a shadow. The same
function draws one tile of the 47-tile autotile set (from the 3 x 3 cells around it) and a whole
scene (from the whole map), so a tile atlas and a composed scene always agree.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from .errors import ValidationFailed
from .ramps import from_oklab, to_oklab
from .vectorpix import oklab_to_srgb, parse_hex, srgb_to_oklab

Rgba = np.ndarray

MAX_TILE = 64
MAX_MAP_CELLS = 96 * 96
MAX_SCENE_PIXELS = 1024 * 1024
# neighbour bits of a cell
N, NE, E, SE, S, SW, W, NW = 1, 2, 4, 8, 16, 32, 64, 128
_EDGES = ((N, NE, NW), (E, NE, SE), (S, SE, SW), (W, SW, NW))


def reduce_mask(mask: int) -> int:
    """A diagonal neighbour only matters when both edge neighbours beside it are present."""
    out = mask & (N | E | S | W)
    if mask & NE and mask & N and mask & E:
        out |= NE
    if mask & SE and mask & S and mask & E:
        out |= SE
    if mask & SW and mask & S and mask & W:
        out |= SW
    if mask & NW and mask & N and mask & W:
        out |= NW
    return out


BLOB47 = sorted({reduce_mask(m) for m in range(256)})
assert len(BLOB47) == 47


def neighbour_mask(cells: np.ndarray, y: int, x: int) -> int:
    """Bitmask of the 8 neighbours of (y, x) that are set; off the map counts as set, so a
    terrain that reaches the map edge keeps going instead of ending in a rim."""
    h, w = cells.shape

    def at(yy: int, xx: int) -> bool:
        return True if not (0 <= yy < h and 0 <= xx < w) else bool(cells[yy, xx])

    mask = 0
    for bit, (dy, dx) in ((N, (-1, 0)), (NE, (-1, 1)), (E, (0, 1)), (SE, (1, 1)),
                          (S, (1, 0)), (SW, (1, -1)), (W, (0, -1)), (NW, (-1, -1))):
        if at(y + dy, x + dx):
            mask |= bit
    return mask


# ------------------------------------------------------------------ morphology

def _offsets(radius: float) -> list[tuple[int, int]]:
    r = int(np.ceil(radius))
    return [(dy, dx) for dy in range(-r, r + 1) for dx in range(-r, r + 1)
            if dy * dy + dx * dx <= radius * radius + 0.25]


def _shift(a: np.ndarray, dy: int, dx: int, fill: bool) -> np.ndarray:
    out = np.full_like(a, fill)
    h, w = a.shape
    ys, yd = (slice(dy, h), slice(0, h - dy)) if dy >= 0 else (slice(0, h + dy), slice(-dy, h))
    xs, xd = (slice(dx, w), slice(0, w - dx)) if dx >= 0 else (slice(0, w + dx), slice(-dx, w))
    out[ys, xs] = a[yd, xd]
    return out


def erode(a: np.ndarray, radius: float) -> np.ndarray:
    if radius <= 0:
        return a.copy()
    out = a.copy()
    for dy, dx in _offsets(radius):
        out &= _shift(a, dy, dx, False)
    return out


def dilate(a: np.ndarray, radius: float) -> np.ndarray:
    if radius <= 0:
        return a.copy()
    out = a.copy()
    for dy, dx in _offsets(radius):
        out |= _shift(a, dy, dx, False)
    return out


def terrain_shape(occupied: np.ndarray, inset: float, rounding: float) -> np.ndarray:
    """Pixel shape of a terrain from its occupancy at pixel resolution (True = terrain cell).

    The edge of the map is treated as more of the same, so a terrain never gets a rim there."""
    pad = int(np.ceil(inset + 2 * rounding)) + 2
    padded = np.pad(occupied, pad, mode="edge")
    shape = erode(padded, inset)
    if rounding > 0:
        shape = dilate(erode(shape, rounding), rounding)       # rounds convex corners
        shape = erode(dilate(shape, rounding), rounding)       # rounds concave corners
    return shape[pad:-pad, pad:-pad] if pad else shape


# ------------------------------------------------------------------ terrain drawing

@dataclass(frozen=True)
class Terrain:
    """How one terrain looks. `texture` is a small seamless RGBA tile that repeats in a grid
    anchored at the map origin, so neighbouring tiles continue each other's pattern."""
    texture: np.ndarray
    rim: tuple[tuple[int, int, int], ...] = ()       # outside in: outline first, then lip
    shadow: tuple[int, int, int] | None = None       # colour of the shadow outside the shape
    shadow_width: int = 0
    inset: float = 0.0
    rounding: float = 0.0
    shadow_dir: tuple[int, int] = (0, 1)             # which way the shadow falls (dx, dy)
    lip: tuple[int, int, int] | None = None          # light edge just inside the rim, lit side
    lip_dir: tuple[int, int] = (-1, -1)              # direction the light comes from (dx, dy)
    under: tuple[int, int, int] | None = None        # darker band on the side away from the light
    under_width: int = 2
    fringe: int = 0                                  # 0 = smooth edge; 1-4 = bushy, bumpy edge
    fringe_seed: int = 0


def _tiled(texture: np.ndarray, h: int, w: int, oy: int, ox: int) -> np.ndarray:
    th, tw = texture.shape[:2]
    ys = (np.arange(h) + oy) % th
    xs = (np.arange(w) + ox) % tw
    return texture[np.ix_(ys, xs)]


def _hash(y: np.ndarray, x: np.ndarray, seed: int) -> np.ndarray:
    """A cheap integer hash of absolute pixel coordinates, so a pattern does not depend on
    where a tile is cut."""
    v = (x.astype(np.uint64) * np.uint64(73856093)) ^ (y.astype(np.uint64) * np.uint64(19349663)) \
        ^ (np.uint64(seed + 1) * np.uint64(83492791))
    v ^= v >> np.uint64(13)
    v *= np.uint64(0x5bd1e995)
    v ^= v >> np.uint64(15)
    return v


def _bumpy(shape: np.ndarray, size: int, seed: int, origin: tuple[int, int]) -> np.ndarray:
    """Scallop the edge: grow small round bumps from some edge pixels, and nibble notches
    from others, at positions fixed by the absolute coordinates."""
    h, w = shape.shape
    yy, xx = np.mgrid[0:h, 0:w]
    hv = _hash(yy + origin[0], xx + origin[1], seed) % np.uint64(97)
    edge_in = shape & ~erode(shape, 1)
    edge_out = dilate(shape, 1) & ~shape
    grow = dilate(edge_out & (hv < np.uint64(8 + 3 * size)), size - 0.4) & ~shape
    cut = dilate(edge_in & (hv > np.uint64(96 - 2 * size)), max(size - 1, 0.5))
    return (shape | grow) & ~(cut & ~erode(shape, size + 1))


def draw_terrain(occupied: np.ndarray, terrain: Terrain, origin: tuple[int, int] = (0, 0)
                 ) -> np.ndarray:
    """RGBA picture of a terrain over the occupancy mask (pixel resolution): transparent where
    the terrain is absent. `origin` is the (y, x) of the mask's top-left inside the map, so
    the texture lines up between tiles."""
    shape = terrain_shape(occupied, terrain.inset, terrain.rounding)
    h, w = shape.shape
    if terrain.fringe > 0:
        shape = _bumpy(shape, terrain.fringe, terrain.fringe_seed, origin)
    out = np.zeros((h, w, 4), np.uint8)
    if terrain.shadow and terrain.shadow_width > 0:
        dx, dy = terrain.shadow_dir
        shade = np.zeros_like(shape)
        for k in range(1, terrain.shadow_width + 1):
            shade |= _shift(shape, dy * k, dx * k, False)
        shade &= ~shape
        out[shade] = (*terrain.shadow, 255)
    out[shape] = _tiled(terrain.texture, h, w, origin[0], origin[1])[shape]
    inner = shape
    for i, _colour in enumerate(terrain.rim):
        peeled = erode(inner, 1)
        ring = inner & ~peeled
        out[ring] = (*terrain.rim[i], 255)
        inner = peeled
    if terrain.under is not None:
        ldx, ldy = terrain.lip_dir
        taken = np.zeros_like(inner)
        for k in range(1, terrain.under_width + 1):
            band = inner & ~_shift(inner, ldy * k, ldx * k, False) & ~taken
            out[band] = (*terrain.under, 255)
            taken |= band
    if terrain.lip is not None:
        ldx, ldy = terrain.lip_dir
        facing = inner & ~_shift(inner, -ldy, -ldx, False)     # edge turned to the light
        out[facing] = (*terrain.lip, 255)
    return out


def blob_tile(mask: int, size: int, terrain: Terrain, origin: tuple[int, int] = (0, 0)
              ) -> np.ndarray:
    """One tile of the autotile set for a neighbour mask, from the 3 x 3 cells around it."""
    cells = np.zeros((3, 3), bool)
    cells[1, 1] = True
    for bit, (cy, cx) in ((N, (0, 1)), (NE, (0, 2)), (E, (1, 2)), (SE, (2, 2)), (S, (2, 1)),
                          (SW, (2, 0)), (W, (1, 0)), (NW, (0, 0))):
        cells[cy, cx] = bool(mask & bit)
    big = np.kron(cells, np.ones((size, size), bool))
    ring = draw_terrain(big, terrain, (origin[0] - size, origin[1] - size))
    return ring[size:2 * size, size:2 * size]


def blob_atlas(size: int, terrain: Terrain, columns: int = 8
               ) -> tuple[np.ndarray, dict[int, tuple[int, int]]]:
    """All 47 tiles in a grid; returns the picture and {reduced mask: (column, row)}."""
    rows = -(-47 // columns)
    atlas = np.zeros((rows * size, columns * size, 4), np.uint8)
    where: dict[int, tuple[int, int]] = {}
    for i, mask in enumerate(BLOB47):
        r, c = divmod(i, columns)
        atlas[r * size:(r + 1) * size, c * size:(c + 1) * size] = blob_tile(mask, size, terrain)
        where[mask] = (c, r)
    return atlas, where


# a mark is a few pixels (dx, dy); the texture scatterer places copies with wrap-around
MARKS: dict[str, tuple[tuple[int, int], ...]] = {
    "dot": ((0, 0),),
    "dash": ((0, 0), (1, 0)),
    "tuft": ((0, 0), (0, 1), (1, 1)),
    "blade": ((0, 0), (0, 1)),
    "pebble": ((0, 0), (1, 0), (0, 1), (1, 1)),
    "stroke": ((0, 0), (1, 0), (2, 0)),
    "clump": ((1, 0), (0, 1), (1, 1), (2, 1), (1, 2)),
    "chevron": ((0, 0), (2, 0), (1, 1)),                 # a small V: a blade pair seen from above
    "spike": ((1, 0), (0, 1), (1, 1), (2, 1)),
    # patches are broad, low-contrast pools of a second tone: they may overlap each other
    # and sit under the small marks, which is what breaks the visible repeat of a texture
    "patch": ((1, 0), (2, 0), (0, 1), (1, 1), (2, 1), (3, 1), (0, 2), (1, 2), (2, 2), (3, 2),
              (1, 3), (2, 3)),
    "patch-wide": ((1, 0), (2, 0), (3, 0), (0, 1), (1, 1), (2, 1), (3, 1), (4, 1), (5, 1),
                   (0, 2), (1, 2), (2, 2), (3, 2), (4, 2), (1, 3), (2, 3), (3, 3), (4, 3)),
}


def scatter_texture(size: int, base: tuple[int, int, int],
                    marks: list[tuple[tuple[int, int, int], str, int]], seed: int = 0,
                    motifs: list[tuple[list[tuple[int, int, tuple[int, int, int]]], int]] | None = None
                    ) -> np.ndarray:
    """A seamless size x size texture: a flat colour with small clusters scattered over it.

    `marks` is a list of (colour, shape, count); shapes are the keys of MARKS. Marks keep a
    one pixel gap from each other (so they read as clusters, not noise) and wrap around the
    edges so the texture tiles. Deterministic for a given seed.

    `motifs` are small drawings, as ([(dx, dy, colour), ...], count): embedded stones, leaf
    litter, a root. They are placed before the marks and never touch each other."""
    if not 4 <= size <= MAX_TILE:
        raise ValidationFailed(f"texture size must be 4..{MAX_TILE}")
    rng = np.random.default_rng(seed)
    tex = np.zeros((size, size, 4), np.uint8)
    tex[...] = (*base, 255)
    taken = np.zeros((size, size), bool)
    for drawing, count in motifs or []:
        for _ in range(count):
            for _try in range(60):
                ox, oy = int(rng.integers(size)), int(rng.integers(size))
                if not any(taken[(oy + dy + ay) % size, (ox + dx + ax) % size] for dx, dy, _c in drawing
                           for ax in (-1, 0, 1) for ay in (-1, 0, 1)):
                    for dx, dy, colour in drawing:
                        tex[(oy + dy) % size, (ox + dx) % size] = (*colour, 255)
                        taken[(oy + dy) % size, (ox + dx) % size] = True
                    break
    for colour, shape, count in marks:
        if shape not in MARKS:
            raise ValidationFailed(f"unknown mark {shape!r}; use one of {sorted(MARKS)}")
        cells = MARKS[shape]
        soft = shape.startswith("patch")
        for _ in range(count):
            for _try in range(40):
                ox, oy = int(rng.integers(size)), int(rng.integers(size))
                pts = [((ox + dx) % size, (oy + dy) % size) for dx, dy in cells]
                near = [((px + ax) % size, (py + ay) % size) for px, py in pts
                        for ax in (-1, 0, 1) for ay in (-1, 0, 1)]
                if soft or not any(taken[py, px] for px, py in near):
                    for px, py in pts:
                        tex[py, px] = (*colour, 255)
                        taken[py, px] = not soft
                    break
    return tex


# ------------------------------------------------------------------ scene

@dataclass(frozen=True)
class Prop:
    """A sprite standing on the ground. `foot` is the pixel (x, y) inside the sprite that sits
    on the middle of the bottom edge of its cell. A `flat` prop lies on the ground (a pit, a
    floor, a puddle): it is painted into the ground picture and casts nothing."""
    pixels: np.ndarray
    foot: tuple[int, int]
    flat: bool = False


@dataclass(frozen=True)
class Decor:
    """Scatter a prop over the cells of one terrain (None = the base ground)."""
    prop: str
    on: str | None
    density: float
    seed: int = 0


@dataclass(frozen=True)
class Cast:
    """Shadows thrown on the ground: the colour that multiplies it, and where one pixel of
    height falls, as (x, y) fractions of a pixel."""

    colour: tuple[int, int, int]
    fall: tuple[float, float]


@dataclass(frozen=True)
class Haze:
    """Air between the viewer and the back of the scene: nothing at row `near`, `strength` of
    `colour` at row `far`. A standing prop takes the haze of its foot, all of it alike."""

    colour: tuple[int, int, int]
    near: int
    far: int
    strength: float


@dataclass(frozen=True)
class Drift:
    """Broad lighter and darker areas over the whole ground, so a repeated texture does not
    read as one flat sheet."""

    size: int
    strength: float
    seed: int


def _pairs(image: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    ys, xs = np.mgrid[0:image.shape[0], 0:image.shape[1]]
    return ys, xs


def _hazed(image: np.ndarray, haze: Haze, row: np.ndarray | int) -> np.ndarray:
    span = haze.near - haze.far
    amount = np.round(np.clip((haze.near - np.asarray(row)) / span, 0, 1) * 5) / 5 * haze.strength
    out = image.copy()
    mix = np.broadcast_to(amount, image.shape[:2])[..., None]
    out[..., :3] = (image[..., :3] * (1 - mix) + np.array(haze.colour) * mix).round().astype(np.uint8)
    return out


def _drifted(image: np.ndarray, drift: Drift) -> np.ndarray:
    """Scale the ground by smooth noise cut into five flat steps with ragged edges."""
    ys, xs = _pairs(image)
    total = np.zeros(image.shape[:2])
    for octave, share in ((1, 0.6), (2, 0.28), (4, 0.12)):
        size = max(drift.size / octave, 2)
        y, x = ys * 1.5 / size, xs / size
        y0, x0 = np.floor(y).astype(int), np.floor(x).astype(int)
        fy, fx = y - y0, x - x0
        fy, fx = fy * fy * (3 - 2 * fy), fx * fx * (3 - 2 * fx)

        def at(a: np.ndarray, b: np.ndarray, salt: int = octave) -> np.ndarray:
            return (_hash(a, b, drift.seed + salt) % np.uint64(1024)).astype(float) / 1023

        low = at(y0, x0) * (1 - fx) + at(y0, x0 + 1) * fx
        high = at(y0 + 1, x0) * (1 - fx) + at(y0 + 1, x0 + 1) * fx
        total += share * (low * (1 - fy) + high * fy)
    ragged = ((_hash(ys // 2, xs // 2, drift.seed + 9) % np.uint64(256)).astype(float) / 255 - 0.5) * 0.09
    step = np.round(np.clip((total + ragged - 0.5) * 2.2, -1, 1) * 2) / 2
    out = image.copy()
    gain = (1 + step * drift.strength)[..., None]
    out[..., :3] = np.clip(image[..., :3] * gain, 0, 255).round().astype(np.uint8)
    return out


def _cast(shade: np.ndarray, prop: Prop, foot_x: int, foot_y: int, fall: tuple[float, float]) -> None:
    """Mark the ground under the silhouette of a prop laid down along `fall`."""
    ys, xs = np.nonzero(prop.pixels[..., 3] > 127)
    tall = np.maximum(prop.foot[1] - ys, 0)
    gx = np.floor(foot_x + xs - prop.foot[0] + tall * fall[0]).astype(int)
    gy = np.floor(foot_y + tall * fall[1]).astype(int)
    for spread in (0, 1):
        ok = (gx >= 0) & (gx < shade.shape[1]) & (gy + spread >= 0) & (gy + spread < shade.shape[0])
        shade[gy[ok] + spread, gx[ok]] = True


def compose_scene(rows: list[str], size: int, base: Terrain, terrains: dict[str, Terrain],
                  props: dict[str, Prop] | None = None, order: str = "",
                  prop_shadow: tuple[int, int, int] | None = None,
                  decor: list[Decor] | None = None,
                  placements: list[tuple[str, int, int]] | None = None,
                  includes: dict[str, str] | None = None, cast: Cast | None = None,
                  haze: Haze | None = None, drift: Drift | None = None
                  ) -> tuple[np.ndarray, np.ndarray]:
    """Draw a map; returns (ground, props), two RGBA pictures of the same size.

    Each character of `rows` is a terrain key (drawn over the base in the order
    given by `order`, later on top) or a prop key (stands on the ground). A prop shadow, when
    asked for, is part of the ground picture; the props picture holds only the props."""
    if not rows or any(len(r) != len(rows[0]) for r in rows):
        raise ValidationFailed("every row of the map must have the same length")
    h, w = len(rows), len(rows[0])
    if h * w > MAX_MAP_CELLS:
        raise ValidationFailed(f"the map is over {MAX_MAP_CELLS} cells")
    if not 4 <= size <= MAX_TILE:
        raise ValidationFailed(f"tile size must be 4..{MAX_TILE}")
    if h * size * w * size > MAX_SCENE_PIXELS:
        raise ValidationFailed(f"the scene would be over {MAX_SCENE_PIXELS} pixels")
    props = props or {}
    layers = order or "".join(k for k in terrains)
    for ch in rows:
        for c in ch:
            if c != "." and c not in terrains and c not in props:
                raise ValidationFailed(f"the map uses {c!r}, which is neither a terrain "
                                       "nor a prop (use '.' for the base terrain)")
    canvas = _tiled(base.texture, h * size, w * size, 0, 0).copy()
    standing = np.zeros_like(canvas)
    for key in layers:
        if key not in terrains:
            continue
        also = (includes or {}).get(key, "")
        cells = np.array([[c == key or c in also for c in r] for r in rows], bool)
        if not cells.any():
            continue
        big = np.kron(cells, np.ones((size, size), bool))
        ground = draw_terrain(big, terrains[key])
        solid = ground[..., 3] > 0
        canvas[solid] = ground[solid]
    if drift is not None:
        canvas = _drifted(canvas, drift)
    if haze is not None:
        ys = np.arange(canvas.shape[0])[:, None] + (_hash(*_pairs(canvas), 5) % 7).astype(int) - 3
        canvas = _hazed(canvas, haze, ys)
    placed: list[tuple[int, int, int, str]] = []     # (foot y, foot x, ..., prop key)
    for y, r in enumerate(rows):
        for x, c in enumerate(r):
            if c in props:
                placed.append(((y + 1) * size, x * size + size // 2, 0, c))
    for key, fx, fy in placements or []:
        if key not in props:
            raise ValidationFailed(f"a placement uses the unknown prop {key!r}")
        placed.append((fy, fx, 2, key))
    for d in decor or []:
        if d.prop not in props:
            raise ValidationFailed(f"decor uses the unknown prop {d.prop!r}")
        if not 0.0 <= d.density <= 1.0:
            raise ValidationFailed("decor density must be between 0 and 1")
        if d.on is not None and d.on not in terrains:
            raise ValidationFailed(f"decor is set on the unknown terrain {d.on!r}")
        for y, r in enumerate(rows):
            for x, c in enumerate(r):
                here = d.on if c == d.on else (None if c == "." or c in props else "?")
                if here != d.on or (d.on is None and c != "."):
                    continue
                gate = int(_hash(np.array([y]), np.array([x]), d.seed)[0] % np.uint64(1000))
                if gate < d.density * 1000:
                    jx = int(_hash(np.array([y]), np.array([x]), d.seed + 7)[0] % np.uint64(size))
                    jy = int(_hash(np.array([y]), np.array([x]), d.seed + 13)[0] % np.uint64(size))
                    placed.append((y * size + jy + 2, x * size + jx, 1, d.prop))
    placed.sort()
    for foot_y, foot_x, _flag, c in placed:
        if props[c].flat:
            blit(canvas, props[c].pixels, foot_x - props[c].foot[0], foot_y - props[c].foot[1])
    placed = [p for p in placed if not props[p[3]].flat]
    if cast is not None:
        shade = np.zeros(canvas.shape[:2], bool)
        for foot_y, foot_x, _flag, c in placed:
            _cast(shade, props[c], foot_x, foot_y, cast.fall)
        tint = np.array(cast.colour) / 255
        canvas[shade, :3] = (canvas[shade, :3] * tint).round().astype(np.uint8)
    for foot_y, foot_x, _flag, c in placed:     # lower rows last: they overlap higher
        prop = props[c]
        px = foot_x - prop.foot[0]
        py = foot_y - prop.foot[1]
        if prop_shadow is not None:
            _blit_shadow(canvas, prop, px, py, prop_shadow)
        blit(standing, prop.pixels if haze is None else _hazed(prop.pixels, haze, foot_y), px, py)
    return canvas, standing


def blit(canvas: np.ndarray, sprite: np.ndarray, px: int, py: int) -> None:
    """Copy the solid pixels of a sprite onto a canvas at (px, py), clipped to the canvas."""
    h, w = sprite.shape[:2]
    y0, x0 = max(py, 0), max(px, 0)
    y1, x1 = min(py + h, canvas.shape[0]), min(px + w, canvas.shape[1])
    if y0 >= y1 or x0 >= x1:
        return
    part = sprite[y0 - py:y1 - py, x0 - px:x1 - px]
    solid = part[..., 3] > 127
    canvas[y0:y1, x0:x1][solid] = part[solid]


def _blit_shadow(canvas: np.ndarray, prop: Prop, px: int, py: int,
                 colour: tuple[int, int, int]) -> None:
    """A flat ellipse under the prop's feet, as wide as the bottom rows of the sprite."""
    solid = prop.pixels[..., 3] > 127
    rows = np.nonzero(solid.any(1))[0]
    if len(rows) == 0:
        return
    base = rows.max()
    band = solid[max(0, base - 2):base + 1]
    cols = np.nonzero(band.any(0))[0]
    if len(cols) == 0:
        return
    cx = px + (cols.min() + cols.max()) / 2.0 + 0.5
    rx = (cols.max() - cols.min() + 1) / 2.0 + 1
    cy = py + base + 0.5
    for yy in range(int(cy) - 1, int(cy) + 3):
        for xx in range(int(cx - rx) - 1, int(cx + rx) + 2):
            if (0 <= yy < canvas.shape[0] and 0 <= xx < canvas.shape[1]
                    and ((xx + 0.5 - cx) / rx) ** 2 + ((yy + 0.5 - cy) / 1.6) ** 2 <= 1.0
                    and canvas[yy, xx, 3] > 0):
                canvas[yy, xx] = (*colour, 255)


# ------------------------------------------------------------------ closed palette

def snap_to_palette(image: np.ndarray, palette: list[tuple[int, int, int]]) -> np.ndarray:
    """Replace every opaque pixel with the nearest palette colour (in Oklab)."""
    if not palette:
        raise ValidationFailed("the palette is empty")
    out = image.copy()
    solid = out[..., 3] > 0
    if not solid.any():
        return out
    pal = srgb_to_oklab(np.array(palette, dtype=np.uint8))
    lab = srgb_to_oklab(out[solid][:, :3])
    idx = ((lab[:, None, :] - pal[None]) ** 2).sum(-1).argmin(1)
    out[solid, :3] = np.array(palette, dtype=np.uint8)[idx]
    out[solid, 3] = 255
    return out


@dataclass(frozen=True)
class Light:
    """A pool of light on the ground: centre, radius in pixels, colour and strength."""

    x: int
    y: int
    radius: int
    colour: tuple[int, int, int]
    strength: float = 1.0
    poly: tuple[tuple[int, int], ...] = ()     # a shaft instead of a pool: an evenly lit polygon


LIGHT_BANDS = 7


def relight(image: np.ndarray, ambient: tuple[int, int, int], lights: list[Light]) -> np.ndarray:
    """Multiply a picture by the ambient colour and add flat-stepped pools of light.

    Each pool is wider than tall, as on a floor seen from above at an angle, and falls in
    bands with a ragged 2 px grain edge, so it stays pixel art: neither a smooth gradient
    nor a target of clean rings."""
    h, w = image.shape[:2]
    gain = np.ones((h, w, 3)) * (np.array(ambient) / 255)
    ys, xs = np.mgrid[0:h, 0:w]
    ragged = (_hash(ys // 2, xs // 2, 11) % 256 / 255 - 0.5) / LIGHT_BANDS
    for light in lights:
        if light.poly:
            lit = Image.new("L", (w, h))
            ImageDraw.Draw(lit).polygon(list(light.poly), fill=255)
            core = lit.filter(ImageFilter.MinFilter(9))
            band = (np.asarray(lit) > 0) * 0.5 + (np.asarray(core) > 0) * 0.5
            gain += band[..., None] * (np.array(light.colour) / 255) * light.strength
            continue
        far = ragged * 1.2 + np.hypot(xs - light.x, (ys - light.y) * 1.5) / light.radius
        fall = np.ceil(np.clip(1 - far, 0, 1) * LIGHT_BANDS) / LIGHT_BANDS
        gain += fall[..., None] * (np.array(light.colour) / 255) * light.strength
    out = image.copy()
    out[..., :3] = np.clip(image[..., :3] * gain, 0, 255).round().astype(np.uint8)
    return out


def choose_palette(images: list[np.ndarray], count: int) -> list[tuple[int, int, int]]:
    """Up to `count` colours that stand for the pictures: the widest apart first, so a small
    accent keeps its own, then each moved to the middle of the pixels it stands for."""
    solid = np.concatenate([im[im[..., 3] > 0][:, :3] for im in images])
    colours, weight = np.unique(solid, axis=0, return_counts=True)
    if len(colours) <= count:
        return [(int(r), int(g), int(b)) for r, g, b in colours]
    lab = np.array([to_oklab((int(r), int(g), int(b))) for r, g, b in colours])
    pull = np.sqrt(weight)
    chosen = [int(weight.argmax())]
    away = np.linalg.norm(lab - lab[chosen[0]], axis=1)
    while len(chosen) < count:
        chosen.append(int((away * pull ** 0.5).argmax()))
        away = np.minimum(away, np.linalg.norm(lab - lab[chosen[-1]], axis=1))
    centres = lab[chosen]
    for _ in range(8):
        owner = np.linalg.norm(lab[:, None] - centres[None], axis=2).argmin(axis=1)
        for i in range(count):
            mine = owner == i
            if mine.any():
                centres[i] = np.average(lab[mine], axis=0, weights=pull[mine])
    return sorted({from_oklab(tuple(float(v) for v in c)) for c in centres})


def colours_in(image: np.ndarray) -> list[tuple[int, int, int]]:
    solid = image[..., 3] > 0
    return sorted({(int(r), int(g), int(b)) for r, g, b in image[solid][:, :3]})


# ------------------------------------------------------------------ UI

def ui_panel(width: int, height: int, *, fill: tuple[int, int, int],
             border: tuple[int, int, int], light: tuple[int, int, int],
             shade: tuple[int, int, int], ink: tuple[int, int, int],
             radius: int = 2, studs: bool = False,
             stud: tuple[int, int, int] | None = None) -> np.ndarray:
    """A framed panel: ink outline, a border band, a light edge on top/left and a shade edge
    on bottom/right (a bevel), and a flat fill. It stretches as a 9-slice with its corners
    kept: the slice margins are `radius + 3` pixels."""
    if width < 12 or height < 12:
        raise ValidationFailed("a panel needs at least 12 x 12 pixels")
    out = np.zeros((height, width, 4), np.uint8)
    yy, xx = np.mgrid[0:height, 0:width]

    def rounded(inset: int, r: int) -> np.ndarray:
        x0, y0, x1, y1 = inset, inset, width - 1 - inset, height - 1 - inset
        cx = np.clip(xx, x0 + r, x1 - r)
        cy = np.clip(yy, y0 + r, y1 - r)
        inside = (xx >= x0) & (xx <= x1) & (yy >= y0) & (yy <= y1)
        return inside & ((xx - cx) ** 2 + (yy - cy) ** 2 <= r * r + 0.5)

    outer = rounded(0, radius + 1)
    band = rounded(1, radius)
    inner = rounded(3, max(radius - 1, 0))
    out[outer] = (*ink, 255)
    out[band] = (*border, 255)
    out[inner] = (*fill, 255)
    lit = band & ~inner & ((yy <= 1) | (xx <= 1))
    dark = band & ~inner & ((yy >= height - 2) | (xx >= width - 2))
    out[lit] = (*light, 255)
    out[dark] = (*shade, 255)
    edge = inner & ((yy == 3) | (xx == 3))
    out[edge] = (*shade, 255)
    if studs:
        c = (*(stud or light), 255)
        for sx, sy in ((2, 2), (width - 3, 2), (2, height - 3), (width - 3, height - 3)):
            out[sy, sx] = c
    return out


def ui_slots(panel: np.ndarray, columns: int, rows: int, slot: int, gap: int,
             left: int, top: int, *, fill: tuple[int, int, int],
             border: tuple[int, int, int] | None, shade: tuple[int, int, int]) -> np.ndarray:
    """Draw a grid of inventory slots (a recessed box each) onto a copy of the panel."""
    h, w = panel.shape[:2]
    if columns < 1 or rows < 1 or slot < 6:
        raise ValidationFailed("slots need columns >= 1, rows >= 1 and a size of at least 6")
    need_w, need_h = left + columns * slot + (columns - 1) * gap, top + rows * slot + (rows - 1) * gap
    if need_w > w - 3 or need_h > h - 3:
        raise ValidationFailed(f"the slot grid needs {need_w + 3} x {need_h + 3} pixels; the panel "
                               f"is {w} x {h}")
    out = panel.copy()
    for r in range(rows):
        for c in range(columns):
            x0, y0 = left + c * (slot + gap), top + r * (slot + gap)
            if border is None:                       # flat tile with a darker lower edge
                out[y0:y0 + slot, x0:x0 + slot] = (*fill, 255)
                out[y0 + slot - 2:y0 + slot, x0:x0 + slot] = (*shade, 255)
                for cx, cy in ((x0, y0), (x0 + slot - 1, y0)):
                    out[cy, cx] = panel[cy, cx]       # softened top corners
                continue
            out[y0:y0 + slot, x0:x0 + slot] = (*border, 255)
            out[y0 + 1:y0 + slot - 1, x0 + 1:x0 + slot - 1] = (*fill, 255)
            out[y0 + 1, x0 + 1:x0 + slot - 1] = (*shade, 255)         # recess: dark top and left
            out[y0 + 1:y0 + slot - 1, x0 + 1] = (*shade, 255)
    return out


def prop_from_map(rows: list[str], legend: dict[str, tuple[int, int, int]],
                  foot: tuple[int, int]) -> Prop:
    """A prop drawn pixel by pixel: one character per pixel, '.' or ' ' transparent, every
    other character a key of `legend`. This is the hand-placed route, for the small props and
    characters where each pixel is a decision."""
    if not rows or any(len(r) != len(rows[0]) for r in rows):
        raise ValidationFailed("every row of a pixel map must have the same length")
    h, w = len(rows), len(rows[0])
    if not (1 <= w <= 128 and 1 <= h <= 128):
        raise ValidationFailed("a pixel map is 1..128 pixels on each side")
    if not (0 <= foot[0] < w and 0 <= foot[1] < h):
        raise ValidationFailed(f"foot {list(foot)} is outside the {w} x {h} map")
    out = np.zeros((h, w, 4), np.uint8)
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch in ". ":
                continue
            if ch not in legend:
                raise ValidationFailed(f"the pixel map uses {ch!r} at row {y}, which the legend "
                                       "does not define")
            out[y, x] = (*legend[ch], 255)
    return Prop(out, foot)


_FONT_ROWS = {
    "A": ".##.|#..#|####|#..#|#..#", "B": "###.|#..#|###.|#..#|###.",
    "C": ".###|#...|#...|#...|.###", "D": "###.|#..#|#..#|#..#|###.",
    "E": "####|#...|###.|#...|####", "F": "####|#...|###.|#...|#...",
    "G": ".###|#...|#.##|#..#|.###", "H": "#..#|#..#|####|#..#|#..#",
    "I": "####|.##.|.##.|.##.|####", "J": "..##|...#|...#|#..#|.##.",
    "K": "#..#|#.#.|##..|#.#.|#..#", "L": "#...|#...|#...|#...|####",
    "M": "#..#|####|####|#..#|#..#", "N": "#..#|##.#|#.##|#..#|#..#",
    "O": ".##.|#..#|#..#|#..#|.##.", "P": "###.|#..#|###.|#...|#...",
    "Q": ".##.|#..#|#..#|#.##|.###", "R": "###.|#..#|###.|#.#.|#..#",
    "S": ".###|#...|.##.|...#|###.", "T": "####|.##.|.##.|.##.|.##.",
    "U": "#..#|#..#|#..#|#..#|.##.", "V": "#..#|#..#|#..#|.##.|.##.",
    "W": "#..#|#..#|####|####|#..#", "X": "#..#|.##.|.##.|.##.|#..#",
    "Y": "#..#|#..#|.##.|.##.|.##.", "Z": "####|...#|.##.|#...|####",
    "0": ".##.|#..#|#..#|#..#|.##.", "1": ".##.|###.|.##.|.##.|####",
    "2": ".##.|#..#|..#.|.#..|####", "3": "###.|...#|.##.|...#|###.",
    "4": "#..#|#..#|####|...#|...#", "5": "####|#...|###.|...#|###.",
    "6": ".##.|#...|###.|#..#|.##.", "7": "####|...#|..#.|.#..|.#..",
    "8": ".##.|#..#|.##.|#..#|.##.", "9": ".##.|#..#|.###|...#|.##.",
    "-": "....|....|.##.|....|....", ":": "....|.#..|....|.#..|....",
    ".": "....|....|....|....|.#..", "/": "...#|..#.|.##.|.#..|#...",
    "+": "....|.#..|###.|.#..|....", "!": ".#..|.#..|.#..|....|.#..",
}
FONT = {k: v.split("|") for k, v in _FONT_ROWS.items()}


def text_width(text: str) -> int:
    return sum(2 if c == " " else 5 for c in text.upper()) - (1 if text else 0)


def draw_text(canvas: np.ndarray, x: int, y: int, text: str, colour: tuple[int, int, int],
              shadow: tuple[int, int, int] | None = None) -> None:
    """Draw upper-case text in a 4 x 5 pixel font (A-Z 0-9 - : . / + !), 1 px between letters."""
    cx = x
    for ch in text.upper():
        if ch == " ":
            cx += 2
            continue
        glyph = FONT.get(ch)
        if glyph is None:
            raise ValidationFailed(f"the pixel font has no {ch!r}; use A-Z 0-9 - : . / + !")
        for gy, row in enumerate(glyph):
            for gx, mark in enumerate(row):
                if mark != "#":
                    continue
                for ox, oy, c in (((1, 1, shadow),) if shadow else ()) + ((0, 0, colour),):
                    px, py = cx + gx + ox, y + gy + oy
                    if 0 <= py < canvas.shape[0] and 0 <= px < canvas.shape[1]:
                        canvas[py, px] = (*c, 255)
        cx += 5


def hex_colour(value: str) -> tuple[int, int, int]:
    return parse_hex(value)


def ramp(base: tuple[int, int, int], steps: int = 4, hue_shift: float = 1.0
         ) -> list[tuple[int, int, int]]:
    """Dark to light ramp of a colour with the hue moving (shadows towards blue-violet, lights
    towards yellow) so material ramps look painted rather than just darker."""
    lab = srgb_to_oklab(np.array([base], dtype=np.uint8))[0]
    out = []
    for i in range(steps):
        t = (i - (steps - 1) / 2.0) / max(steps - 1, 1)             # -0.5 .. 0.5
        c = lab + np.array([t * 0.34, 0, 0]) \
            + (np.array([0.0, -0.014, -0.036]) * -t * 2 if t < 0 else
               np.array([0.0, 0.008, 0.026]) * t * 2) * hue_shift
        c[0] = min(max(c[0], 0.08), 0.97)
        rgb = oklab_to_srgb(np.array([c]))[0]
        out.append((int(rgb[0]), int(rgb[1]), int(rgb[2])))
    return out
