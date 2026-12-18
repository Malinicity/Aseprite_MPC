"""Worked surfaces for part-built sprites: chiselled stone, crystal, bark, fur, scales, foliage.

A large mass filled with two or three flat tones looks rough next to a hand-placed figure.
This gives each mass small forms of its own material, all lit from one side: every form has a
lit face, a shaded face and an edge, so the mass reads as made of something. Tones are always
whole steps of the material's ramp, never blends, and everything comes from a fixed hash, so
the same part is always drawn the same way. Pure: no Aseprite.
"""

from __future__ import annotations

import math

import numpy as np

from .errors import ValidationFailed

KINDS = ("stone", "crystal", "bark", "fur", "scales", "leaves", "needles", "smooth")
LIGHT = np.array([-0.55, -0.66, 0.51])     # from the upper left, towards the viewer
Cells = dict[tuple[int, int], float]


def _noise(a: np.ndarray, b: np.ndarray, seed: int) -> np.ndarray:
    """A fixed value from 0 to 1 for each pair of integers."""
    a, b = np.asarray(a, np.int64), np.asarray(b, np.int64)
    h = ((a + 4099) * 374761393 + (b + 4099) * 668265263 + (seed + 1) * 2246822519) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((h >> 12) & 0xFFFF) / 65535


def _depth(mask: np.ndarray, limit: int) -> np.ndarray:
    """How many pixels each cell lies inside the shape, up to `limit`."""
    depth = np.zeros(mask.shape)
    inside = mask.copy()
    for _ in range(limit):
        depth += inside
        shrunk = inside.copy()
        shrunk[1:] &= inside[:-1]
        shrunk[:-1] &= inside[1:]
        shrunk[:, 1:] &= inside[:, :-1]
        shrunk[:, :-1] &= inside[:, 1:]
        inside = shrunk
    return depth


def _round(mask: np.ndarray, bevel: int) -> tuple[np.ndarray, np.ndarray]:
    """Slope of a mass that is rounded over `bevel` pixels at its edge and flat inside."""
    depth = _depth(mask, bevel)
    for _ in range(max(1, bevel // 2)):
        wide = np.pad(depth, 1, mode="edge")
        depth = (wide[:-2, 1:-1] + wide[2:, 1:-1] + wide[1:-1, :-2] + wide[1:-1, 2:] + 2 * depth) / 6
    gy, gx = np.gradient(depth)
    return -gx * 1.5, -gy * 1.5


def _lit(nx: np.ndarray, ny: np.ndarray) -> np.ndarray:
    """Light from -1 to 1 on faces leaning by (nx, ny)."""
    length = np.sqrt(nx ** 2 + ny ** 2 + 1)
    return (nx * LIGHT[0] + ny * LIGHT[1] + LIGHT[2]) / length


def _facets(xs, ys, size: int, seed: int, stretch: float) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Irregular cells: the cell of each pixel and how close it is to the next cell."""
    near = np.full(xs.shape, 1e9)
    second = np.full(xs.shape, 1e9)
    owner = np.zeros(xs.shape, np.int64)
    gx, gy = xs // size, np.floor(ys / (size * stretch)).astype(np.int64)
    for i in (-2, -1, 0, 1, 2):
        for j in (-2, -1, 0, 1, 2):
            cx, cy = gx + i, gy + j
            px = (cx + 0.15 + 0.7 * _noise(cx, cy, seed)) * size
            py = (cy + 0.15 + 0.7 * _noise(cx, cy, seed + 77)) * size * stretch
            far = np.hypot(xs - px, (ys - py) / stretch)
            closer = far < near
            second = np.where(closer, near, np.minimum(second, far))
            owner = np.where(closer, cx * 7919 + cy, owner)
            near = np.where(closer, far, near)
    return owner, near, second


def _shingles(xs, ys, size: int, seed: int, ragged: float) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Overlapping tongues that hang down, upper rows over lower ones. Returns the place
    across (-1 to 1) and along (0 top, 1 tip) its own tongue, and the tongue's own value."""
    tall = max(2, round(size * 0.75))
    across = np.zeros(xs.shape)
    along = np.full(xs.shape, -1.0)
    own = np.zeros(xs.shape)
    row = ys // tall
    for step in (2, 1, 0):
        # the row that started higher up hangs over the ones below it
        r = row - step
        wander = (r % 2) * size / 2
        col = np.floor((xs + wander) / size).astype(np.int64)
        value = _noise(col, r, seed)
        mid = (col + 0.5) * size - wander + (value - 0.5) * size * 0.4
        t = (xs + 0.5 - mid) / (size * 0.62)
        reach = tall * (1.75 + 0.5 * _noise(col, r, seed + 5))
        fringe = ragged * size * 0.45 * (_noise(xs, r, seed + 9) - 0.5)
        tip = reach * np.sqrt(np.clip(1 - t ** 2, 0, 1)) + fringe
        down = ys - r * tall
        take = (down <= tip) & (along < 0)
        across = np.where(take, t, across)
        along = np.where(take, down / np.maximum(tip, 1), along)
        own = np.where(take, value, own)
    return across, np.where(along < 0, 1.0, along), own


def levels(cells: set[tuple[int, int]], kind: str, *, size: int, seed: int, bevel: int,
           flow: tuple[int, int] = (0, 1),
           along: dict[tuple[int, int], tuple[float, float]] | None = None) -> Cells:
    """Light of every pixel of a mass, from 0 (darkest tone) to 1 (lightest).

    `along` gives, for limbs, the (distance along, place across -1 to 1) of each pixel; the
    grain of bark and fur then follows the limb instead of `flow`."""
    if kind not in KINDS:
        raise ValidationFailed(f"surface kind must be one of {', '.join(KINDS)}")
    if not cells:
        return {}
    x0, y0 = min(x for x, _ in cells) - 1, min(y for _, y in cells) - 1
    w, h = max(x for x, _ in cells) - x0 + 2, max(y for _, y in cells) - y0 + 2
    mask = np.zeros((h, w), bool)
    for x, y in cells:
        mask[y - y0, x - x0] = True
    ys, xs = np.mgrid[y0:y0 + h, x0:x0 + w]
    nx, ny = _round(mask, bevel)
    extra = np.zeros((h, w))
    if kind in ("stone", "crystal"):
        glass = kind == "crystal"
        owner, near, second = _facets(xs, ys, size, seed, 1.5 if glass else 0.85)
        tilt = 1.25 if glass else 0.75
        nx = nx * (0.6 if glass else 1) + (_noise(owner, owner * 0, seed + 1) - 0.5) * 2 * tilt
        ny = ny * (0.6 if glass else 1) + (_noise(owner, owner * 0, seed + 2) - 0.5) * 2 * tilt
        gap = second - near
        ahead = np.roll(np.roll(owner, 1, 0), 1, 1) != owner       # edge that faces the light
        behind = np.roll(np.roll(owner, -1, 0), -1, 1) != owner
        if glass:
            extra += np.where(ahead & (_noise(owner, owner * 0, seed + 3) > 0.35), 0.3, 0)
        else:
            open_ = _noise(owner, owner * 0, seed + 3) > 0.3
            extra += np.where(behind & (gap < 1.6) & open_, -0.42, 0) + np.where(ahead & open_, 0.16, 0)
            extra += np.where(_noise(xs, ys, seed + 4) > 0.955, -0.2, 0)
    elif kind in ("bark", "fur"):
        length = math.hypot(*flow) or 1.0
        fx, fy = flow[0] / length, flow[1] / length
        u, v = xs * fx + ys * fy, xs * -fy + ys * fx
        if along is not None:
            for (x, y), (run, side) in along.items():
                if 0 <= y - y0 < h and 0 <= x - x0 < w:
                    u[y - y0, x - x0], v[y - y0, x - x0] = run, side
        if kind == "bark":
            # cords that run with the limb and drift a little across it
            lane = np.floor(v / max(1, size / 2) + 0.35 * np.sin(u / (size * 1.6) + seed))
            part = np.floor(u / (size * 2.2) + _noise(lane, lane * 0, seed) * 5)
            extra += (_noise(lane, part, seed + 1) - 0.5) * 0.62
            extra += np.where(_noise(lane, np.floor(u / 2), seed + 2) > 0.9, -0.3, 0)
        else:
            lane = np.floor(v / max(1, size / 3))
            lock = np.floor(u / size + _noise(lane, lane * 0, seed) * 3)
            tip = u / size + _noise(lane, lane * 0, seed) * 3 - lock
            extra += 0.34 - 0.62 * tip + (_noise(lane, lock, seed + 1) - 0.5) * 0.4
    elif kind != "smooth":
        ragged = {"scales": 0.0, "leaves": 1.0, "needles": 1.7}[kind]
        across, run, own = _shingles(xs, ys, size, seed, ragged)
        nx = nx * 0.9 + across * (0.7 if kind == "scales" else 0.5)
        ny = ny * 0.9
        extra += 0.3 - 0.62 * run + (own - 0.5) * 0.3
        if kind != "scales":
            extra += (_noise((xs + ys) // 2, ys // 2, seed + 6) - 0.5) * 0.22
    level = 0.5 + 0.62 * (_lit(nx, ny) - 0.42) + extra * 0.62
    return {(int(x), int(y)): float(level[y - y0, x - x0]) for x, y in cells}


def limb(path: list[list[int]], widths: list[float]) -> dict[tuple[int, int], tuple[float, float]]:
    """Pixels of a tapering limb along a smooth curve through `path`, as (distance along,
    pixels off the middle)."""
    points = np.array(path, float)
    ends = np.vstack([2 * points[0] - points[1], points, 2 * points[-1] - points[-2]])
    curve = []
    for i in range(1, len(ends) - 2):
        a, b, c, d = ends[i - 1:i + 3]
        for t in np.linspace(0, 1, 24, endpoint=False):
            curve.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2
                                + (3 * b - a - 3 * c + d) * t ** 3))
    curve.append(points[-1])
    line = np.array(curve)
    step = np.hypot(*np.diff(line, axis=0).T)
    run = np.concatenate([[0], np.cumsum(step)])
    half = np.interp(run / max(run[-1], 1e-6), np.linspace(0, 1, len(widths)), widths) / 2
    way = np.gradient(line, axis=0)
    way /= np.maximum(np.hypot(*way.T), 1e-6)[:, None]
    reach = math.ceil(max(half)) + 1
    x0, y0 = np.floor(line.min(0)).astype(int) - reach
    x1, y1 = np.ceil(line.max(0)).astype(int) + reach
    out = {}
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            off = np.array([x, y]) - line
            far = np.hypot(*off.T)
            i = int((far - half).argmin())
            if far[i] <= max(0.5, half[i]):
                side = way[i, 0] * off[i, 1] - way[i, 1] * off[i, 0]
                out[(x, y)] = (float(run[i]), float(side))
    return out
