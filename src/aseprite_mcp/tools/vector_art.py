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
from ..core import asefile, vectorpix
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


def _options(colors, palette, outline, outline_strength, ink, detail, cleanup, seed,
             shade=0.0, light="top-left") -> dict:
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
    overwrite: bool = False,
) -> dict[str, Any]:
    """Turn an SVG drawing into true pixel art: a layered .aseprite on a fixed pixel grid.

    This is the route for detailed subjects (a full character, a monster, a prop with
    form): draw the subject as SVG shapes, where curves, overlaps and clipped shade shapes
    are easy, and let this reduce it to pixels. Each output pixel takes the palette colour
    that wins a vote over the block of source pixels it stands for; a colour far from the
    block's average is favoured (`detail`) so a thin dark line or a bright catchlight is
    not outvoted. A lone pixel nearly the colour of its surroundings is absorbed; a lone
    pixel that differs a lot (an eye, a glint) is kept.

    How to draw for it, learned from measured results:
      * Use a viewBox with the same aspect as `width` x `height`. The figure should fill
        it, leaving about 1/50 of margin for the keyline.
      * Size matters more than anything: a face or a hand is decided pixel by pixel.
        Under about 48 px tall expect to refine it by hand; 64 to 96 px holds a drawing
        with eyes, fingers and a belt buckle; a full character of 48 x 72 is the practical
        minimum with a face.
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
        outline: "outer" adds a keyline around the figure (default), "none" does not.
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
        overwrite: Replace `output` if it exists.
    """
    dst = ensure_output_path(output, overwrite=overwrite)
    opts = _options(colors, palette, outline, outline_strength, ink, detail, cleanup, seed,
                    shade, light)
    art = vectorpix.pixelize_svg(svg, int(width), int(height), supersample=int(supersample), **opts)
    return _write(art, dst)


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
        outline: "outer" adds a keyline around the figure (default), "none" does not.
        outline_strength: How far the keyline colour moves toward `ink`, 0 to 1.
        ink: Keyline colour the edge colours darken toward.
        detail: 0 to 1; how strongly a small, different colour beats the block's majority.
        cleanup: Absorb isolated near-duplicate pixels (default True).
        seed: Palette derivation seed.
        shade: 0 to 1 (default 0 = off); see `svg_to_pixel_art`.
        light: top-left (default), top, top-right, left or right.
        overwrite: Replace `output` if it exists.
    """
    src = resolve_path(source)
    if not src.is_file():
        raise AsepriteError(f"No such image: {src}")
    check_image_dimensions(str(src))
    dst = ensure_output_path(output, overwrite=overwrite)
    opts = _options(colors, palette, outline, outline_strength, ink, detail, cleanup, seed,
                    shade, light)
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
