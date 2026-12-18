"""Vector (SVG) or high-resolution art in, true pixel art out.

The model draws in a medium that allows detail (curves, overlapping shapes, clipped shade
shapes) and this module turns that drawing into pixels on a real grid: one palette shared
by every layer, one colour per pixel chosen by a vote over the block of source pixels it
stands for, lone specks removed, and a keyline added around the figure. It is deterministic:
the same drawing and settings always give the same pixels.

Nothing here can read a file or the network on behalf of a drawing: SVG that points outside
itself, carries a doctype or entity, scripts, text or embedded images is refused before it is
parsed by anything that could follow it.
"""

from __future__ import annotations

import io
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field

import numpy as np
from PIL import Image

from .errors import ValidationFailed

MAX_SVG_CHARS = 1_000_000
MAX_CANVAS_EDGE = 256
MAX_SUPERSAMPLE = 16
MAX_HIRES_PIXELS = 6_000_000
MAX_LAYERS = 64
MAX_COLORS = 64

SVG_NS = "http://www.w3.org/2000/svg"
_FORBIDDEN = {"script", "foreignobject", "image", "text", "tspan", "textpath", "iframe",
              "audio", "video", "animate", "set", "animatemotion", "animatetransform"}
_SHARED = {"defs", "style", "clippath", "mask", "lineargradient", "radialgradient", "pattern",
           "filter", "symbol", "marker", "title", "desc", "metadata"}
_LAYER_PREFIXES = ("layer-", "layer_")
_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 _-]{0,31}$")
_URL = re.compile(r"url\(\s*['\"]?\s*([^)'\"\s]*)")

Pixels = dict[tuple[int, int], tuple[int, int, int]]


# ------------------------------------------------------------------ colour

def srgb_to_oklab(rgb: np.ndarray) -> np.ndarray:
    c = rgb.astype(np.float64) / 255.0
    lin = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    m1 = np.array([[0.4122214708, 0.5363325363, 0.0514459929],
                   [0.2119034982, 0.6806995451, 0.1073969566],
                   [0.0883024619, 0.2817188376, 0.6299787005]])
    lms = np.cbrt(lin @ m1.T)
    m2 = np.array([[0.2104542553, 0.7936177850, -0.0040720468],
                   [1.9779984951, -2.4285922050, 0.4505937099],
                   [0.0259040371, 0.7827717662, -0.8086757660]])
    return lms @ m2.T


def oklab_to_srgb(lab: np.ndarray) -> np.ndarray:
    m2i = np.array([[1.0, 0.3963377774, 0.2158037573],
                    [1.0, -0.1055613458, -0.0638541728],
                    [1.0, -0.0894841775, -1.2914855480]])
    lms = (lab @ m2i.T) ** 3
    m1i = np.array([[4.0767416621, -3.3077115913, 0.2309699292],
                    [-1.2684380046, 2.6097574011, -0.3413193965],
                    [-0.0041960863, -0.7034186147, 1.7076147010]])
    lin = np.clip(lms @ m1i.T, 0.0, 1.0)
    c = np.where(lin <= 0.0031308, lin * 12.92, 1.055 * lin ** (1 / 2.4) - 0.055)
    return np.clip(np.round(c * 255), 0, 255).astype(np.uint8)


def parse_hex(colour: str) -> tuple[int, int, int]:
    h = colour.strip().lstrip("#")
    if len(h) == 3:
        h = "".join(ch * 2 for ch in h)
    if len(h) != 6 or any(ch not in "0123456789abcdefABCDEF" for ch in h):
        raise ValidationFailed(f"expected #RRGGBB, got {colour!r}")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


# ------------------------------------------------------------------ SVG safety and layers

def sanitize_svg(svg: str) -> ET.Element:
    """Parse an SVG only after refusing everything that could reach outside it."""
    if not isinstance(svg, str) or not svg.strip():
        raise ValidationFailed("svg is empty")
    if len(svg) > MAX_SVG_CHARS:
        raise ValidationFailed(f"svg is {len(svg)} characters; the limit is {MAX_SVG_CHARS}")
    lowered = svg.lower()
    for bad in ("<!doctype", "<!entity", "<?xml-stylesheet", "@import"):
        if bad in lowered:
            raise ValidationFailed(f"svg contains {bad!r}, which is not allowed")
    try:
        root = ET.fromstring(svg)
    except ET.ParseError as exc:
        raise ValidationFailed(f"svg is not well-formed XML: {exc}") from exc
    if _local(root.tag) != "svg":
        raise ValidationFailed("the root element must be <svg>")
    for el in root.iter():
        tag = _local(el.tag)
        if tag in _FORBIDDEN:
            raise ValidationFailed(f"<{tag}> is not allowed (no scripts, text, images or animation)")
        for name, value in el.attrib.items():
            if _local(name) == "href" and not value.startswith("#"):
                raise ValidationFailed(f"href {value!r} points outside the drawing; only #ids")
            if _local(name).startswith("on"):
                raise ValidationFailed(f"event attribute {name!r} is not allowed")
            for target in _URL.findall(value):
                if not target.startswith("#"):
                    raise ValidationFailed(f"url({target}) points outside the drawing; only #ids")
        for target in _URL.findall(el.text or ""):
            if not target.startswith("#"):
                raise ValidationFailed(f"url({target}) in <{tag}> points outside the drawing")
    return root


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1].lower() if isinstance(tag, str) else ""


def split_layers(root: ET.Element) -> list[tuple[str, str]]:
    """`[(name, svg_text)]` bottom to top. Groups with id `layer-NAME` become layers.

    Shared definitions (gradients, clip paths, styles) travel with every layer. Anything
    else drawn at the top level goes to a bottom layer called `art`. With no layer groups
    the whole drawing is one layer called `art`.
    """
    ET.register_namespace("", SVG_NS)
    ET.register_namespace("xlink", "http://www.w3.org/1999/xlink")
    shared, layers, loose = [], [], []
    for child in root:
        tag = _local(child.tag)
        gid = child.attrib.get("id", "")
        if tag in _SHARED:
            shared.append(child)
        elif tag == "g" and gid.lower().startswith(_LAYER_PREFIXES):
            layers.append((gid[6:], child))
        else:
            loose.append(child)
    if not layers:
        return [("art", ET.tostring(root, encoding="unicode"))]
    names = [n for n, _ in layers]
    if len(set(names)) != len(names):
        raise ValidationFailed(f"layer names must be unique; got {names}")
    for n in names + (["art"] if loose else []):
        if not _NAME.match(n):
            raise ValidationFailed(f"layer name {n!r}: use letters, digits, space, - or _ (max 32)")
    if len(layers) + bool(loose) > MAX_LAYERS:
        raise ValidationFailed(f"at most {MAX_LAYERS} layers")
    out: list[tuple[str, str]] = []
    groups = ([("art", loose)] if loose else []) + [(n, [g]) for n, g in layers]
    for name, members in groups:
        clone = ET.Element(root.tag, dict(root.attrib))
        for el in [*shared, *members]:
            clone.append(el)
        out.append((name, ET.tostring(clone, encoding="unicode")))
    return out


# ------------------------------------------------------------------ rasterising

def rasterize(svg_text: str, width: int, height: int) -> np.ndarray:
    """RGBA uint8 array of exactly (height, width), straight alpha."""
    try:
        import resvg_py
    except ImportError as exc:  # pragma: no cover - declared dependency
        raise ValidationFailed("the resvg-py package is required for SVG input") from exc
    try:
        png = bytes(resvg_py.svg_to_bytes(svg_string=svg_text, width=width, height=height,
                                          skip_system_fonts=True))
    except (ValueError, RuntimeError) as exc:
        raise ValidationFailed(f"the svg could not be rendered: {exc}") from exc
    return _png_to_rgba(png, width, height)


def _png_to_rgba(png: bytes, width: int, height: int) -> np.ndarray:
    im = Image.open(io.BytesIO(png)).convert("RGBA")
    if im.size != (width, height):
        im = im.resize((width, height), Image.Resampling.BOX)
    return np.asarray(im).copy()


def remove_flat_background(rgba: np.ndarray, tolerance: float = 0.06) -> np.ndarray:
    """Make the background transparent: the colour the border is mostly made of, as far
    as it connects to the border, so a light colour inside the figure is left alone."""
    out = rgba.copy()
    if (out[..., 3] < 250).mean() > 0.2:
        return out  # already has a transparent background
    h, w = out.shape[:2]
    border = np.concatenate([out[0, :, :3], out[-1, :, :3], out[:, 0, :3], out[:, -1, :3]])
    vals, counts = np.unique(border, axis=0, return_counts=True)
    bg = vals[counts.argmax()]
    lab = srgb_to_oklab(out[..., :3].reshape(-1, 3)).reshape(h, w, 3)
    near = np.sqrt(((lab - srgb_to_oklab(bg[None])[0]) ** 2).sum(-1)) < tolerance
    seen = np.zeros((h, w), bool)
    seen[0, :] |= near[0, :]
    seen[-1, :] |= near[-1, :]
    seen[:, 0] |= near[:, 0]
    seen[:, -1] |= near[:, -1]
    while True:
        grown = seen.copy()
        grown[1:, :] |= seen[:-1, :]
        grown[:-1, :] |= seen[1:, :]
        grown[:, 1:] |= seen[:, :-1]
        grown[:, :-1] |= seen[:, 1:]
        grown &= near
        if (grown == seen).all():
            break
        seen = grown
    out[seen, 3] = 0
    return out


# ------------------------------------------------------------------ palette

def _kmeans(sample: np.ndarray, k: int, iters: int = 14, seed: int = 0) -> np.ndarray:
    rng = np.random.default_rng(seed)
    cent = [sample[rng.integers(len(sample))]]
    for _ in range(k - 1):
        d = np.min(((sample[:, None, :] - np.array(cent)[None]) ** 2).sum(-1), axis=1)
        total = d.sum()
        cent.append(sample[rng.choice(len(sample), p=d / total)] if total > 0 else sample[0])
    cent = np.array(cent)
    for _ in range(iters):
        assign = ((sample[:, None, :] - cent[None]) ** 2).sum(-1).argmin(1)
        for j in range(k):
            members = assign == j
            if members.any():
                cent[j] = sample[members].mean(0)
    return cent


def build_palette(rgba: np.ndarray, colors: int, locked: list[tuple[int, int, int]] | None = None,
                  seed: int = 0) -> np.ndarray:
    """Oklab palette centres. A locked palette is used as given; otherwise k-means plus a few
    entries for small, far-away colours (a catchlight, a glint) that k-means would absorb."""
    if locked:
        return srgb_to_oklab(np.array(locked, dtype=np.uint8))
    px = rgba[rgba[..., 3] > 127][:, :3]
    if len(px) == 0:
        raise ValidationFailed("the drawing is empty: nothing opaque to make pixels from")
    lab = srgb_to_oklab(px)
    rng = np.random.default_rng(seed)
    pool = lab[rng.choice(len(lab), min(len(lab), 200_000), replace=False)]
    boost = min(3, max(0, colors // 7))
    k0 = max(1, min(colors - boost, len(np.unique(px, axis=0))))
    cent = _kmeans(pool[:60_000], k0, seed=seed)
    for _ in range(boost):
        d = np.sqrt(((pool[:, None, :] - cent[None]) ** 2).sum(-1)).min(1)
        if d.max() < 0.14:
            break
        cent = np.vstack([cent, pool[d.argmax()]])
    keep: list[np.ndarray] = []
    for c in cent:
        if all(np.sqrt(((c - o) ** 2).sum()) > 0.012 for o in keep):
            keep.append(c)
    cent = np.array(keep)
    return cent[np.argsort(cent[:, 0])]


def _label(rgba: np.ndarray, cent: np.ndarray) -> np.ndarray:
    h, w = rgba.shape[:2]
    flat = rgba.reshape(-1, 4)
    out = np.full(len(flat), -1, np.int32)
    solid = np.nonzero(flat[:, 3] > 127)[0]
    for start in range(0, len(solid), 200_000):
        idx = solid[start:start + 200_000]
        lab = srgb_to_oklab(flat[idx, :3])
        out[idx] = ((lab[:, None, :] - cent[None]) ** 2).sum(-1).argmin(1)
    return out.reshape(h, w)


# ------------------------------------------------------------------ reduction

def _vote(label: np.ndarray, cent: np.ndarray, s: int, detail: float,
          alpha_cut: float) -> tuple[np.ndarray, int]:
    """One palette index per block of s x s source pixels, -1 where the block is mostly empty.

    The vote favours a colour that differs from the block's average (`detail`), which is what
    keeps a thin dark line or a bright glint from being outvoted by the colour around it.
    """
    h, w = label.shape[0] // s, label.shape[1] // s
    k = len(cent)
    solid = (label >= 0).reshape(h, s, w, s).sum((1, 3)).astype(np.float64)
    cover = solid / (s * s)
    counts = np.stack([(label == c).reshape(h, s, w, s).sum((1, 3)) for c in range(k)],
                      axis=-1).astype(np.float64)
    if detail > 0:
        total = counts.sum(-1, keepdims=True).clip(1)
        mean = (counts[..., None] * cent[None, None]).sum(2) / total
        dist = np.sqrt(((cent[None, None] - mean[:, :, None, :]) ** 2).sum(-1))
        counts = counts * (1.0 + detail * dist * 5.0)
    idx = counts.argmax(-1).astype(np.int32)
    drop = (cover < alpha_cut) | (counts.sum(-1) == 0)
    partial = int(((cover > 0) & (cover < alpha_cut)).sum())
    idx[drop] = -1
    return idx, partial


def _despeckle(idx: np.ndarray, cent: np.ndarray, threshold: float = 0.10,
               iterations: int = 2) -> tuple[np.ndarray, int]:
    """Absorb single pixels into the colour around them when it is nearly the same colour.

    A pixel that differs a lot from its surroundings is a detail (an eye, a glint), not
    noise, and is kept.
    """
    removed = 0
    idx = idx.copy()
    for _ in range(iterations):
        pad = np.pad(idx, 1, constant_values=-1)
        nb = np.stack([pad[:-2, 1:-1], pad[2:, 1:-1], pad[1:-1, :-2], pad[1:-1, 2:]], axis=-1)
        alone = (idx >= 0) & ~(nb == idx[..., None]).any(-1) & ((nb >= 0).sum(-1) >= 3)
        for y, x in np.argwhere(alone):
            vals = nb[y, x][nb[y, x] >= 0]
            major = int(np.bincount(vals).argmax())
            if np.sqrt(((cent[idx[y, x]] - cent[major]) ** 2).sum()) < threshold:
                idx[y, x] = major
                removed += 1
    return idx, removed


# ------------------------------------------------------------------ result

@dataclass
class PixelArt:
    width: int
    height: int
    layers: dict[str, Pixels] = field(default_factory=dict)
    palette: list[tuple[int, int, int]] = field(default_factory=list)
    stats: dict = field(default_factory=dict)

    def flatten(self) -> Pixels:
        out: Pixels = {}
        for pixels in self.layers.values():
            out.update(pixels)
        return out


def _mix(a: tuple[int, int, int], b: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    return (round(a[0] + (b[0] - a[0]) * t), round(a[1] + (b[1] - a[1]) * t),
            round(a[2] + (b[2] - a[2]) * t))


def _outline(art: PixelArt, ink: tuple[int, int, int], strength: float) -> int:
    """Keyline around the whole figure: each empty pixel touching it takes the darkest of the
    ink-tinted colours of the figure pixels beside it, so the line follows the colour it hugs."""
    top = art.flatten()
    line: Pixels = {}
    clipped = 0
    for (x, y), colour in top.items():
        tinted = _mix(colour, ink, strength)
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = (x + dx, y + dy)
            if n in top:
                continue
            if not (0 <= n[0] < art.width and 0 <= n[1] < art.height):
                clipped += 1
                continue
            old = line.get(n)
            if old is None or sum(tinted) < sum(old):
                line[n] = tinted
    art.layers["outline"] = line
    return clipped


LIGHTS = {"top-left": (-1, -1), "top": (0, -1), "top-right": (1, -1), "left": (-1, 0),
          "right": (1, 0)}
_WARM = np.array([0.0, 0.006, 0.02])   # Oklab direction of a warm light (towards yellow)
_COOL = np.array([0.0, -0.012, -0.03])  # ... and of a cool shadow (towards blue / violet)
_SHADE_MIN_AREA = 40
_SHADE_MIN_LIGHTNESS = 0.30  # keylines and other near-black colours are not shaded


def _components(grid: np.ndarray) -> list[tuple[int, np.ndarray]]:
    """4-connected regions of equal value (>= 0): a list of (value, (n, 2) array of y, x)."""
    h, w = grid.shape
    seen = np.zeros((h, w), bool)
    out: list[tuple[int, np.ndarray]] = []
    for y0 in range(h):
        for x0 in range(w):
            if seen[y0, x0] or grid[y0, x0] < 0:
                continue
            value = grid[y0, x0]
            stack = [(y0, x0)]
            seen[y0, x0] = True
            cells = []
            while stack:
                y, x = stack.pop()
                cells.append((y, x))
                for ny, nx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                    if 0 <= ny < h and 0 <= nx < w and not seen[ny, nx] and grid[ny, nx] == value:
                        seen[ny, nx] = True
                        stack.append((ny, nx))
            out.append((int(value), np.array(cells)))
    return out


def _shade_pair(colour: tuple[int, int, int], strength: float
                ) -> tuple[tuple[int, int, int], tuple[int, int, int]]:
    """(shadow, light) of a colour: the shadow darker and pushed towards blue-violet, the light
    brighter and pushed towards yellow; a hue shift, not just a lightness change."""
    lab = srgb_to_oklab(np.array([colour], dtype=np.uint8))[0]
    chroma = max(float(np.hypot(lab[1], lab[2])), 0.04)
    dark = lab + np.array([-0.10 * strength, 0, 0]) + _COOL * strength * (1.0 + chroma * 2.0)
    dark[0] = max(dark[0], 0.12)
    lite = lab + np.array([0.06 * strength, 0, 0]) + _WARM * strength * (1.0 + chroma * 2.0)
    lite[0] = min(lite[0], 0.97)
    out = oklab_to_srgb(np.array([dark, lite]))
    return (int(out[0][0]), int(out[0][1]), int(out[0][2])), (int(out[1][0]), int(out[1][1]),
                                                              int(out[1][2]))


def _nearest(colour: tuple[int, int, int], palette: list[tuple[int, int, int]]
             ) -> tuple[int, int, int]:
    lab = srgb_to_oklab(np.array([colour], dtype=np.uint8))[0]
    pal = srgb_to_oklab(np.array(palette, dtype=np.uint8))
    return palette[int(((pal - lab) ** 2).sum(-1).argmin())]


def _cel_shade(art: PixelArt, strength: float, light: str,
               locked: list[tuple[int, int, int]] | None) -> int:
    """Two extra tones per flat region: a shadow band on the side away from the light and a
    highlight band on the side facing it, both hue-shifted. Works on the visible picture so a
    part hidden under another is not shaded. Thin parts (no room for both bands) and
    near-black colours are left alone. Returns how many pixels changed."""
    if strength <= 0:
        return 0
    if light not in LIGHTS:
        raise ValidationFailed(f"light must be one of {sorted(LIGHTS)}")
    dx, dy = LIGHTS[light]
    owner: dict[tuple[int, int], str] = {}
    for name, pixels in art.layers.items():
        for key in pixels:
            owner[key] = name
    top = art.flatten()
    if not top:
        return 0
    colours = sorted(set(top.values()))
    code = {c: i for i, c in enumerate(colours)}
    grid = np.full((art.height, art.width), -1, np.int32)
    for (x, y), c in top.items():
        grid[y, x] = code[c]
    pair: dict[tuple[int, int, int], tuple[tuple[int, int, int], tuple[int, int, int]]] = {}
    changed = 0
    for value, cells in _components(grid):
        if len(cells) < _SHADE_MIN_AREA:
            continue
        colour = colours[value]
        if srgb_to_oklab(np.array([colour], dtype=np.uint8))[0][0] < _SHADE_MIN_LIGHTNESS:
            continue
        ys, xs = cells[:, 0], cells[:, 1]
        member = np.zeros_like(grid, bool)
        member[ys, xs] = True
        thick = min(int(ys.max() - ys.min()) + 1, int(xs.max() - xs.min()) + 1)
        band = 1 if thick < 10 else 2

        def inside(py: int, px: int, member: np.ndarray = member) -> bool:
            return 0 <= py < art.height and 0 <= px < art.width and bool(member[py, px])

        if colour not in pair:
            shadow, lite = _shade_pair(colour, strength)
            if locked:
                shadow, lite = _nearest(shadow, locked), _nearest(lite, locked)
            pair[colour] = (shadow, lite)
        shadow, lite = pair[colour]
        for y, x in cells:
            facing = not inside(y + dy, x + dx)        # the edge turned to the light
            away = not all(inside(y - dy * k, x - dx * k) for k in range(1, band + 1))
            if facing and not away:
                new = lite
            elif away and not facing:
                new = shadow
            else:
                continue
            if new != colour:
                art.layers[owner[(int(x), int(y))]][(int(x), int(y))] = new
                changed += 1
    return changed


# ------------------------------------------------------------------ volume and part lines

# light direction per name: (x, y, z) with y pointing down, z towards the viewer
_LIGHT3 = {"top-left": (-0.55, -0.65, 0.52), "top": (0.0, -0.8, 0.6), "top-right": (0.55, -0.65, 0.52),
           "left": (-0.8, -0.2, 0.55), "right": (0.8, -0.2, 0.55)}
_WARM_SHADOW = np.array([0.0, 0.007, -0.008])
# (lightness offset, hue pull) per tone: deep shadow, shadow, base, light, highlight
_TONES = ((-0.24, _COOL, 2.6), (-0.12, _COOL, 1.4), (0.0, _WARM, 0.0), (0.09, _WARM, 1.0),
          (0.17, _WARM, 1.7))
_DETAIL_PREFIX = "detail"            # left as drawn: no volume, no part line
_FLAT_PREFIX = "flat"                # no volume, but part lines still apply
_TONE_CUTS = (0.12, 0.42, 0.74, 0.93)


def _tone_colour(colour: tuple[int, int, int], tone: int, strength: float
                 ) -> tuple[int, int, int]:
    """One of five tones of a colour; tone 2 is the colour itself."""
    if tone == 2:
        return colour
    offset, pull, amount = _TONES[tone]
    lab = srgb_to_oklab(np.array([colour], dtype=np.uint8))[0]
    if tone < 2 and lab[1] > -0.02 and lab[2] > 0.03:
        pull = _WARM_SHADOW       # skin, leather, blond: shadows redden, not grey or green
    if float(np.hypot(lab[1], lab[2])) < 0.045:
        pull = pull * 0.2           # stone, steel, bone: keep greys grey
    out = lab + np.array([offset * strength, 0, 0]) + pull * amount * strength
    out[0] = min(max(out[0], 0.14), 0.97)
    rgb = oklab_to_srgb(np.array([out]))[0]
    return int(rgb[0]), int(rgb[1]), int(rgb[2])


def _mask_of(art: PixelArt, pixels: Pixels) -> np.ndarray:
    mask = np.zeros((art.height, art.width), bool)
    for x, y in pixels:
        mask[y, x] = True
    return mask


def _inflate(mask: np.ndarray) -> np.ndarray:
    """Height field of a silhouette inflated like a soft solid: round near the edge, flat on
    top of wide areas."""
    pad = np.pad(mask, 1)
    inner = pad[1:-1, 1:-1]
    ring = ~pad & (np.roll(pad, 1, 0) | np.roll(pad, -1, 0) | np.roll(pad, 1, 1)
                   | np.roll(pad, -1, 1))
    ry, rx = np.nonzero(ring)
    iy, ix = np.nonzero(inner)
    dist = np.zeros(mask.shape)
    if len(iy) and len(ry):
        for start in range(0, len(iy), 2000):
            cy, cx = iy[start:start + 2000] + 1, ix[start:start + 2000] + 1
            d = np.sqrt(((cy[:, None] - ry[None]) ** 2 + (cx[:, None] - rx[None]) ** 2).min(1))
            dist[cy - 1, cx - 1] = d
    radius = max(1.5, min(float(dist.max()), 11.0))
    near = np.minimum(dist, radius)
    height = np.sqrt(np.maximum(radius ** 2 - (radius - near) ** 2, 0.0))
    soft = np.pad(height, 1, mode="edge")
    height = sum(soft[1 + dy:soft.shape[0] - 1 + dy, 1 + dx:soft.shape[1] - 1 + dx]
                 for dy in (-1, 0, 1) for dx in (-1, 0, 1)) / 9.0
    return height * mask


def _tone_map(mask: np.ndarray, light: str) -> np.ndarray:
    """Tone index 0..4 for every pixel of the mask (-1 outside), from the inflated normals."""
    if light not in _LIGHT3:
        raise ValidationFailed(f"light must be one of {sorted(_LIGHT3)}")
    height = _inflate(mask)
    gy, gx = np.gradient(np.pad(height, 1))
    gx, gy = gx[1:-1, 1:-1], gy[1:-1, 1:-1]
    norm = np.sqrt(gx * gx + gy * gy + 1.0)
    lx, ly, lz = np.array(_LIGHT3[light]) / np.linalg.norm(_LIGHT3[light])
    lit = (-gx * lx - gy * ly + lz) / norm
    tones = np.searchsorted(np.array(_TONE_CUTS), lit).astype(np.int32)
    tones[~mask] = -1
    for _ in range(2):                              # no lone pixel of a tone
        pad = np.pad(tones, 1, constant_values=-1)
        nb = np.stack([pad[:-2, 1:-1], pad[2:, 1:-1], pad[1:-1, :-2], pad[1:-1, 2:]], -1)
        for y, x in np.argwhere(mask & ~(nb == tones[..., None]).any(-1)):
            around = nb[y, x][nb[y, x] >= 0]
            if len(around):
                tones[y, x] = int(np.bincount(around).argmax())
    return tones


def _shifted(mask: np.ndarray, dx: int, dy: int) -> np.ndarray:
    """`out[y, x] = mask[y + dy, x + dx]`, False outside the canvas."""
    h, w = mask.shape
    out = np.zeros_like(mask)
    out[max(-dy, 0):h + min(-dy, 0), max(-dx, 0):w + min(-dx, 0)] = \
        mask[max(dy, 0):h + min(dy, 0), max(dx, 0):w + min(dx, 0)]
    return out


def _band_map(mask: np.ndarray, light: str) -> np.ndarray:
    """Hard-edged cel bands: a shadow crescent on the side away from the light, a thinner
    lit band on the side facing it, flat colour between."""
    if light not in LIGHTS:
        raise ValidationFailed(f"light must be one of {sorted(LIGHTS)}")
    dx, dy = LIGHTS[light]
    area = int(mask.sum())
    reach = max(1, min(round(area ** 0.5 * 0.2), 5))
    tones = np.where(mask, 2, -1).astype(np.int32)
    if area < 6:
        return tones
    shadow = mask & ~_shifted(mask, -dx * reach, -dy * reach)
    lit_reach = max(1, reach // 2)
    lit = mask & ~_shifted(mask, dx * lit_reach, dy * lit_reach) & ~shadow
    if reach >= 3:                                  # keep one pixel of base colour at the rim
        lit &= _shifted(mask, dx, dy)
        tones[mask & ~_shifted(mask, -dx, -dy)] = 0
    tones[shadow & (tones != 0)] = 1
    tones[lit] = 3
    return tones


def _volume(art: PixelArt, strength: float, light: str,
            locked: list[tuple[int, int, int]] | None, style: str = "round") -> int:
    """Shade every layer as its own rounded solid, and let each layer above cast a short
    shadow on what is under it. Layers named `detail...` or `flat...` are left as drawn."""
    if strength <= 0:
        return 0
    names = [n for n in art.layers if not n.startswith((_DETAIL_PREFIX, _FLAT_PREFIX))]
    masks = {n: _mask_of(art, art.layers[n]) for n in names}
    cache: dict[tuple[tuple[int, int, int], int], tuple[int, int, int]] = {}
    ldx, ldy = LIGHTS[light]
    above = np.zeros((art.height, art.width), bool)
    changed = 0
    for name in reversed(names):                    # top first, so casters are known
        mask = masks[name]
        tones = _band_map(mask, light) if style == "cel" else _tone_map(mask, light)
        cast = np.zeros_like(above)
        for k in (1, 2):
            shifted = np.zeros_like(above)
            h, w = above.shape
            sy, sx = -ldy * k, -ldx * k             # shadow falls away from the light
            shifted[max(sy, 0):h + min(sy, 0), max(sx, 0):w + min(sx, 0)] = \
                above[max(-sy, 0):h + min(-sy, 0), max(-sx, 0):w + min(-sx, 0)]
            cast |= shifted
        tones = np.where(mask & cast & ~above, np.maximum(tones - 1, 0), tones)
        for (x, y), colour in list(art.layers[name].items()):
            key = (colour, int(tones[y, x]))
            if key not in cache:
                new = _tone_colour(colour, key[1], strength)
                cache[key] = _nearest(new, locked) if locked and new != colour else new
            if cache[key] != colour:
                art.layers[name][(x, y)] = cache[key]
                changed += 1
        above |= mask
    return changed


def _part_lines(art: PixelArt, ink: tuple[int, int, int], strength: float,
                locked: list[tuple[int, int, int]] | None) -> int:
    """A dark line on the lower part wherever a part above it ends, so overlapping masses
    read as separate. `detail...` layers cast no line."""
    order = list(art.layers)
    owner: dict[tuple[int, int], int] = {}
    for i, name in enumerate(order):
        for key in art.layers[name]:
            owner[key] = i
    lines: dict[tuple[int, int], tuple[int, int, int]] = {}
    for (x, y), i in owner.items():
        if order[i].startswith(_DETAIL_PREFIX):
            continue
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            j = owner.get((x + dx, y + dy))
            if j is not None and j > i and not order[j].startswith(_DETAIL_PREFIX):
                colour = _mix(art.layers[order[i]][(x, y)], ink, strength)
                lines[(x, y)] = _nearest(colour, locked) if locked else colour
                break
    for key, colour in lines.items():
        art.layers[order[owner[key]]][key] = colour
    return len(lines)


def _limit_colours(art: PixelArt, limit: int) -> int:
    """Merge the closest colours (weighted by how much each is used) until at most `limit`
    remain; returns how many colours were merged away."""
    counts: dict[tuple[int, int, int], int] = {}
    for pixels in art.layers.values():
        for c in pixels.values():
            counts[c] = counts.get(c, 0) + 1
    if len(counts) <= limit:
        return 0
    colours = list(counts)
    lab = srgb_to_oklab(np.array(colours, dtype=np.uint8))
    weight = np.array([counts[c] for c in colours], dtype=np.float64)
    alive = list(range(len(colours)))
    to: dict[int, int] = {}
    dist = np.sqrt(((lab[:, None, :] - lab[None, :, :]) ** 2).sum(-1))
    np.fill_diagonal(dist, np.inf)
    while len(alive) > limit:
        # cheapest merge: close colours, preferring to drop a rarely used one
        sub = dist[np.ix_(alive, alive)] * np.minimum.outer(weight[alive], weight[alive]) ** 0.35
        i, j = np.unravel_index(int(np.argmin(sub)), sub.shape)
        a, b = alive[int(i)], alive[int(j)]
        keep, drop = (a, b) if weight[a] >= weight[b] else (b, a)
        weight[keep] += weight[drop]
        to[drop] = keep
        alive.remove(drop)

    def final(i: int) -> int:
        while i in to:
            i = to[i]
        return i

    swap = {c: colours[final(i)] for i, c in enumerate(colours)}
    for pixels in art.layers.values():
        for key, c in pixels.items():
            pixels[key] = swap[c]
    return len(colours) - len(alive)


def pixelize(
    layer_images: list[tuple[str, np.ndarray]],
    composite: np.ndarray,
    width: int,
    height: int,
    *,
    margin: int,
    supersample: int,
    colors: int = 20,
    palette: list[tuple[int, int, int]] | None = None,
    outline: str = "outer",
    outline_strength: float = 0.62,
    ink: tuple[int, int, int] = (0x24, 0x1A, 0x2E),
    detail: float = 0.4,
    cleanup: bool = True,
    alpha_cut: float = 0.5,
    seed: int = 0,
    shade: float = 0.0,
    light: str = "top-left",
    volume: float = 0.0,
    max_colors: int = 0,
    volume_style: str = "round",
) -> PixelArt:
    """Pixelize layer renders (each (H, W, 4) with H = content_h * supersample)."""
    if outline not in ("outer", "none", "parts"):
        raise ValidationFailed("outline must be 'outer', 'parts' or 'none'")
    if not 0.0 <= outline_strength <= 1.0 or not 0.0 <= detail <= 1.0:
        raise ValidationFailed("outline_strength and detail must be between 0 and 1")
    if not 0.0 <= shade <= 1.0 or not 0.0 <= volume <= 1.0:
        raise ValidationFailed("shade and volume must be between 0 and 1")
    cent = build_palette(composite, colors, palette, seed)
    art = PixelArt(width, height)
    partial_total = removed_total = 0
    for name, rgba in layer_images:
        label = _label(rgba, cent)
        idx, partial = _vote(label, cent, supersample, detail, alpha_cut)
        removed = 0
        if cleanup:
            idx, removed = _despeckle(idx, cent)
        partial_total += partial
        removed_total += removed
        rgb = oklab_to_srgb(cent)
        pixels: Pixels = {}
        for y, x in np.argwhere(idx >= 0):
            r, g, b = rgb[idx[y, x]]
            pixels[(int(x) + margin, int(y) + margin)] = (int(r), int(g), int(b))
        art.layers[name] = pixels
    if volume_style not in ("round", "cel"):
        raise ValidationFailed("volume_style must be 'round' or 'cel'")
    if volume > 0 and light not in LIGHTS:
        raise ValidationFailed(f"light must be one of {sorted(LIGHTS)}")
    shaded = _volume(art, volume, light, palette, volume_style) + _cel_shade(art, shade, light, palette)
    lines = _part_lines(art, ink, outline_strength, palette) if outline == "parts" else 0
    clipped = _outline(art, ink, outline_strength) if outline in ("outer", "parts") else 0
    if max_colors and not 2 <= max_colors <= MAX_COLORS:
        raise ValidationFailed(f"max_colors must be 0 or 2..{MAX_COLORS}")
    merged = _limit_colours(art, max_colors) if max_colors else 0
    used = {c for px in art.layers.values() for c in px.values()}
    art.palette = sorted(used, key=lambda c: (sum(c), c))
    count = sum(len(px) for name, px in art.layers.items() if name != "outline")
    warnings = []
    if count == 0:
        warnings.append("no pixel survived: the drawing is empty or too small for this canvas")
    if clipped:
        warnings.append(f"{clipped} outline pixel(s) fell outside the canvas; leave a margin")
    if height < 48 and width < 48:
        warnings.append("under 48 px a face or a hand is decided pixel by pixel; "
                        "expect to refine it by hand")
    art.stats = {"colors_used": len(art.palette), "palette_entries": len(cent),
                 "pixels": count, "isolated_pixels_absorbed": removed_total,
                 "partial_blocks_dropped": partial_total, "outline_clipped": clipped,
                 "shaded_pixels": shaded, "part_line_pixels": lines, "colors_merged": merged,
                 "warnings": warnings}
    return art


def pixelize_svg(svg: str, width: int, height: int, *, supersample: int = 8,
                 margin: int | None = None, **options) -> PixelArt:
    """Render an SVG (optionally split into layers) and pixelize it onto a width x height canvas."""
    check_canvas(width, height, supersample)
    outline = options.get("outline", "outer")
    m = (1 if outline in ("outer", "parts") else 0) if margin is None else margin
    cw, ch = width - 2 * m, height - 2 * m
    if cw < 4 or ch < 4:
        raise ValidationFailed("the canvas is too small for its margin")
    check_hires(cw, ch, supersample)
    root = sanitize_svg(svg)
    parts = split_layers(root)
    composite = rasterize(ET.tostring(root, encoding="unicode"), cw * supersample, ch * supersample)
    images = ([("art", composite)] if len(parts) == 1 and parts[0][0] == "art" else
              [(name, rasterize(text, cw * supersample, ch * supersample)) for name, text in parts])
    art = pixelize(images, composite, width, height, margin=m, supersample=supersample, **options)
    keyline = ["outline"] if outline in ("outer", "parts") else []
    art.stats.update({"content_size": [cw, ch], "margin": m, "supersample": supersample,
                      "layers": [n for n, _ in images] + keyline})
    return art


def pixelize_png(png: bytes, width: int, height: int, *, supersample: int = 8,
                 margin: int | None = None, remove_background: bool = True,
                 **options) -> PixelArt:
    """Pixelize an existing picture (a PNG), fitted to the canvas without distortion."""
    check_canvas(width, height, supersample)
    outline = options.get("outline", "outer")
    m = (1 if outline in ("outer", "parts") else 0) if margin is None else margin
    cw, ch = width - 2 * m, height - 2 * m
    check_hires(cw, ch, supersample)
    try:
        src = Image.open(io.BytesIO(png)).convert("RGBA")
    except (OSError, ValueError) as exc:
        raise ValidationFailed(f"the source is not a readable image: {exc}") from exc
    if remove_background:
        # Before fitting: the transparent bands fitting adds around a picture of another
        # aspect would otherwise read as "already has a transparent background".
        before = np.asarray(src)
        cleared = remove_flat_background(before.copy())
        if (before[..., 3] > 127).any() and not (cleared[..., 3] > 127).any():
            raise ValidationFailed("remove_background cleared the whole picture: it is one flat colour. "
                                   "Pass remove_background=False to keep it")
        src = Image.fromarray(cleared, "RGBA")
    hi = _png_to_rgba_fit(src, cw * supersample, ch * supersample)
    return _finish_png(hi, width, height, m, supersample, options, src.size)


def _png_to_rgba_fit(src: Image.Image, w: int, h: int) -> np.ndarray:
    """Scale to fit inside w x h keeping the aspect, centred on a transparent canvas."""
    scale = min(w / src.width, h / src.height)
    nw, nh = max(1, round(src.width * scale)), max(1, round(src.height * scale))
    fitted = src.resize((nw, nh), Image.Resampling.BOX if scale < 1 else Image.Resampling.LANCZOS)
    canvas = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    canvas.paste(fitted, ((w - nw) // 2, (h - nh) // 2))
    return np.asarray(canvas).copy()


def _finish_png(hi: np.ndarray, width: int, height: int, m: int, s: int, options: dict,
                source_size: tuple[int, int]) -> PixelArt:
    art = pixelize([("art", hi)], hi, width, height, margin=m, supersample=s, **options)
    keyline = ["outline"] if options.get("outline", "outer") in ("outer", "parts") else []
    art.stats.update({"content_size": [width - 2 * m, height - 2 * m], "margin": m,
                      "supersample": s, "source_size": list(source_size),
                      "layers": ["art", *keyline]})
    return art


def check_canvas(width: int, height: int, supersample: int) -> None:
    if not (4 <= width <= MAX_CANVAS_EDGE and 4 <= height <= MAX_CANVAS_EDGE):
        raise ValidationFailed(f"width and height must be 4..{MAX_CANVAS_EDGE}")
    if not 1 <= supersample <= MAX_SUPERSAMPLE:
        raise ValidationFailed(f"supersample must be 1..{MAX_SUPERSAMPLE}")


def check_hires(cw: int, ch: int, supersample: int) -> None:
    if cw * ch * supersample * supersample > MAX_HIRES_PIXELS:
        raise ValidationFailed(
            f"{cw}x{ch} at supersample {supersample} is over {MAX_HIRES_PIXELS} source pixels; "
            "lower the supersample")


def check_colors(colors: int) -> None:
    if not 2 <= colors <= MAX_COLORS:
        raise ValidationFailed(f"colors must be 2..{MAX_COLORS}")
