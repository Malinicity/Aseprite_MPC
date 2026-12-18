"""Vector / image to pixel art: the pure core (no Aseprite)."""

from __future__ import annotations

import io

import numpy as np
import pytest
from PIL import Image

from aseprite_mcp.core import vectorpix as v
from aseprite_mcp.core.errors import ValidationFailed

DISC = (
    '<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 64 64">'
    '<circle cx="32" cy="32" r="26" fill="#cc3344"/>'
    '<rect x="26" y="22" width="12" height="4" fill="#ffee88"/></svg>'
)
LAYERED = (
    '<svg xmlns="http://www.w3.org/2000/svg" width="32" height="32" viewBox="0 0 32 32">'
    '<defs><linearGradient id="g"><stop offset="0" stop-color="#fff"/>'
    '<stop offset="1" stop-color="#46a"/></linearGradient></defs>'
    '<g id="layer-body"><rect x="6" y="6" width="20" height="20" fill="url(#g)"/></g>'
    '<g id="layer-gem"><circle cx="16" cy="16" r="4" fill="#d22"/></g></svg>'
)


def _px(svg: str = DISC, w: int = 32, h: int = 32, **kw) -> v.PixelArt:
    return v.pixelize_svg(svg, w, h, colors=kw.pop("colors", 8), seed=kw.pop("seed", 0), **kw)


def test_pixelize_is_deterministic() -> None:
    a, b = _px(), _px()
    assert a.layers == b.layers and a.palette == b.palette


def test_disc_is_centred_and_keylined() -> None:
    art = _px()
    body = art.layers["art"]
    xs = [x for x, _ in body]
    ys = [y for _, y in body]
    assert abs((min(xs) + max(xs)) / 2 - 15.5) <= 1 and abs((min(ys) + max(ys)) / 2 - 15.5) <= 1
    outline = art.layers["outline"]
    assert outline and not set(outline) & set(body)
    # every keyline pixel touches the figure, and is darker than the colour it touches
    for (x, y), c in outline.items():
        near = [body[n] for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)) if n in body]
        assert near and sum(c) < min(sum(n) for n in near)


def test_outline_none_adds_no_layer_and_no_margin() -> None:
    art = _px(outline="none")
    assert "outline" not in art.layers
    assert art.stats["margin"] == 0


def test_layers_follow_the_groups_bottom_to_top() -> None:
    art = _px(LAYERED, outline="none")
    assert list(art.layers) == ["body", "gem"]
    assert art.stats["layers"] == ["body", "gem"]
    # each layer is rendered on its own, so they overlap like real layers: the gem is red,
    # the body under it is not, and the gem layer holds only the gem
    gem, body = art.layers["gem"], art.layers["body"]
    assert (16, 16) in gem and (16, 16) in body and gem[(16, 16)] != body[(16, 16)]
    assert len(gem) < len(body) and (8, 8) in body and (8, 8) not in gem


def test_a_locked_palette_is_the_only_palette() -> None:
    locked = [(204, 51, 68), (255, 238, 136)]
    art = _px(palette=locked, outline="none")
    assert set(art.palette) <= set(locked)


def test_thin_dark_line_survives_the_vote() -> None:
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="40" height="40" viewBox="0 0 40 40">'
           '<rect x="4" y="4" width="32" height="32" fill="#e8c8a0"/>'
           '<rect x="4" y="19" width="32" height="2.4" fill="#201020"/></svg>')
    art = v.pixelize_svg(svg, 40, 40, colors=6, outline="none", detail=0.4, supersample=8)
    dark = [p for p, c in art.layers["art"].items() if sum(c) < 200]
    assert len(dark) >= 28  # the line is kept across the width, not outvoted by the skin


def test_a_lone_off_colour_pixel_is_a_detail_not_noise() -> None:
    cent = v.srgb_to_oklab(np.array([[200, 160, 120], [30, 20, 40]], dtype=np.uint8))
    idx = np.zeros((7, 7), np.int32)
    idx[3, 3] = 1
    kept, removed = v._despeckle(idx, cent)
    assert removed == 0 and kept[3, 3] == 1
    near = v.srgb_to_oklab(np.array([[200, 160, 120], [204, 162, 122]], dtype=np.uint8))
    kept, removed = v._despeckle(idx, near)
    assert removed == 1 and kept[3, 3] == 0


def test_empty_drawing_is_refused() -> None:
    svg = '<svg xmlns="http://www.w3.org/2000/svg" width="8" height="8"><g/></svg>'
    with pytest.raises(ValidationFailed, match="empty"):
        v.pixelize_svg(svg, 16, 16)


@pytest.mark.parametrize("bad", [
    '<!DOCTYPE svg [<!ENTITY x "y">]><svg xmlns="http://www.w3.org/2000/svg"/>',
    '<svg xmlns="http://www.w3.org/2000/svg"><script>1</script></svg>',
    '<svg xmlns="http://www.w3.org/2000/svg"><text>hi</text></svg>',
    '<svg xmlns="http://www.w3.org/2000/svg" xmlns:x="http://www.w3.org/1999/xlink">'
    '<image x:href="file:///etc/passwd"/></svg>',
    '<svg xmlns="http://www.w3.org/2000/svg"><rect width="4" height="4" '
    'fill="url(http://evil.example/x)"/></svg>',
    '<svg xmlns="http://www.w3.org/2000/svg"><use href="C:/secret.svg"/></svg>',
    '<svg xmlns="http://www.w3.org/2000/svg"><rect onload="x()" width="4" height="4"/></svg>',
    '<svg xmlns="http://www.w3.org/2000/svg"><style>@import url(http://e/x.css);</style></svg>',
    "<not-svg/>",
    "<svg",
    "",
])
def test_unsafe_or_broken_svg_is_refused(bad: str) -> None:
    with pytest.raises(ValidationFailed):
        v.sanitize_svg(bad)


def test_internal_references_are_allowed() -> None:
    v.sanitize_svg(LAYERED)


def test_limits_are_enforced() -> None:
    with pytest.raises(ValidationFailed):
        v.pixelize_svg(DISC, 300, 32)
    with pytest.raises(ValidationFailed):
        v.pixelize_svg(DISC, 32, 32, supersample=40)
    with pytest.raises(ValidationFailed):
        v.pixelize_svg(DISC, 256, 256, supersample=16)  # 16.7 M source pixels
    with pytest.raises(ValidationFailed):
        v.check_colors(1)
    with pytest.raises(ValidationFailed):
        v.sanitize_svg("<svg xmlns='http://www.w3.org/2000/svg'>" + " " * v.MAX_SVG_CHARS + "</svg>")


def test_duplicate_and_bad_layer_names_are_refused() -> None:
    dup = ('<svg xmlns="http://www.w3.org/2000/svg"><g id="layer-a"><rect width="9" height="9"/></g>'
           '<g id="layer-a"><rect width="5" height="5"/></g></svg>')
    with pytest.raises(ValidationFailed, match="unique"):
        v.split_layers(v.sanitize_svg(dup))


def test_small_canvas_warns_that_faces_need_hand_work() -> None:
    assert any("48 px" in w for w in _px(w=32, h=32).stats["warnings"])
    big = _px(w=64, h=64)
    assert not any("48 px" in w for w in big.stats["warnings"])


def test_outline_beyond_the_canvas_is_reported() -> None:
    full = ('<svg xmlns="http://www.w3.org/2000/svg" width="8" height="8" viewBox="0 0 8 8">'
            '<rect width="8" height="8" fill="#3366cc"/></svg>')
    art = v.pixelize_svg(full, 16, 16, margin=0, colors=4)
    assert art.stats["outline_clipped"] > 0
    assert any("fell outside" in w for w in art.stats["warnings"])


def test_png_input_fits_without_distortion_and_drops_a_flat_background() -> None:
    im = Image.new("RGBA", (200, 100), (240, 240, 240, 255))
    for x in range(60, 140):
        for y in range(20, 80):
            im.putpixel((x, y), (20, 120, 200, 255))
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    art = v.pixelize_png(buf.getvalue(), 40, 40, colors=4, outline="none")
    body = art.layers["art"]
    xs = {x for x, _ in body}
    ys = {y for _, y in body}
    assert body and all(sum(c) < 700 for c in body.values())  # the near-white ground is gone
    assert (max(xs) - min(xs) + 1) > (max(ys) - min(ys) + 1)  # 80x60 keeps its 4:3 shape
    assert abs((max(xs) + min(xs)) / 2 - 19.5) <= 1.5


def test_unreadable_png_is_refused() -> None:
    with pytest.raises(ValidationFailed):
        v.pixelize_png(b"not an image", 16, 16)


# ------------------------------------------------------------- volume and part lines

PARTS = (
    '<svg xmlns="http://www.w3.org/2000/svg" width="40" height="40" viewBox="0 0 40 40">'
    '<g id="layer-body"><ellipse cx="20" cy="22" rx="17" ry="15" fill="#4f9a62"/></g>'
    '<g id="layer-arm"><ellipse cx="14" cy="24" rx="8" ry="9" fill="#4f9a62"/></g>'
    '<g id="layer-flat-face"><rect x="22" y="12" width="10" height="8" fill="#ffd0b0"/></g>'
    '<g id="layer-detail-eye"><rect x="25" y="14" width="2" height="3" fill="#201020"/></g></svg>'
)


def _parts(**kw) -> v.PixelArt:
    return v.pixelize_svg(PARTS, 40, 40, colors=8, seed=0, **kw)


def _lightness(c) -> float:
    return float(v.srgb_to_oklab(np.array([c], dtype=np.uint8))[0][0])


@pytest.mark.parametrize("style", ["round", "cel"])
def test_volume_lights_the_side_facing_the_light(style: str) -> None:
    flat = _parts()
    art = _parts(volume=1.0, volume_style=style, light="top-left")
    body = art.layers["body"]
    assert set(body) == set(flat.layers["body"])
    xs = [x for x, _ in body]
    ys = [y for _, y in body]
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    top_left = [_lightness(c) for (x, y), c in body.items() if x < cx - 6 and y < cy - 4]
    low_right = [_lightness(c) for (x, y), c in body.items() if x > cx + 6 and y > cy + 4]
    assert np.mean(top_left) > np.mean(low_right) + 0.05
    assert art.stats["shaded_pixels"] > 0


def test_volume_leaves_flat_and_detail_layers_as_drawn() -> None:
    flat, art = _parts(), _parts(volume=1.0)
    assert art.layers["flat-face"] == flat.layers["flat-face"]
    assert art.layers["detail-eye"] == flat.layers["detail-eye"]


def test_light_direction_mirrors_the_shading() -> None:
    left = _parts(volume=1.0, volume_style="cel", light="top-left").layers["body"]
    right = _parts(volume=1.0, volume_style="cel", light="top-right").layers["body"]
    assert left != right


def test_part_lines_separate_overlapping_masses() -> None:
    plain = _parts()
    art = _parts(outline="parts")
    changed = {k for k, c in art.layers["body"].items() if plain.layers["body"].get(k) != c}
    assert changed and art.stats["part_line_pixels"] >= len(changed)
    arm = art.layers["arm"]
    for x, y in changed:                                   # the line hugs the part above
        assert any(n in arm or n in art.layers["flat-face"]
                   for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)))
        assert _lightness(art.layers["body"][(x, y)]) < _lightness(plain.layers["body"][(x, y)])
    assert "outline" in art.layers


def test_detail_layers_cast_no_part_line() -> None:
    art = _parts(outline="parts")
    eye = art.layers["detail-eye"]
    face = art.layers["flat-face"]
    plain = _parts().layers["flat-face"]
    beside_eye = [k for k in face if any(n in eye for n in ((k[0] + 1, k[1]), (k[0] - 1, k[1])))]
    assert beside_eye and all(face[k] == plain[k] for k in beside_eye)


def test_max_colors_caps_the_result() -> None:
    art = _parts(volume=1.0, outline="parts", max_colors=6)
    used = {c for layer in art.layers.values() for c in layer.values()}
    assert len(used) <= 6 and art.stats["colors_merged"] > 0


def test_volume_with_a_locked_palette_stays_inside_it() -> None:
    locked = ["#1b1020", "#2f6a44", "#4f9a62", "#8fca7a", "#ffd0b0"]
    art = v.pixelize_svg(PARTS, 40, 40, palette=[v.parse_hex(c) for c in locked],
                         volume=1.0, outline="parts", seed=0)
    used = {c for layer in art.layers.values() for c in layer.values()}
    keyline = set(art.layers["outline"].values())
    assert used - keyline <= {v.parse_hex(c) for c in locked}


def test_greys_keep_grey_shadows() -> None:
    for tone in (0, 1, 3, 4):
        r, g, b = v._tone_colour((140, 134, 126), tone, 1.0)
        assert max(r, g, b) - min(r, g, b) <= 24


@pytest.mark.parametrize("kw", [{"volume": 1.5}, {"volume_style": "soft"}, {"max_colors": 1},
                                {"max_colors": 999}, {"outline": "all"},
                                {"volume": 1.0, "light": "below"}])
def test_bad_volume_arguments_are_refused(kw: dict) -> None:
    with pytest.raises(ValidationFailed):
        _parts(**kw)
