"""The vector-art tools against a real Aseprite: SVG in, layered sprite out, compared."""

from __future__ import annotations

import pytest
from PIL import Image

from aseprite_mcp.core.errors import ValidationFailed
from aseprite_mcp.tools import vector_art
from aseprite_mcp.tools.export import export_png
from aseprite_mcp.tools.inspect import get_sprite_info

SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" width="48" height="72" viewBox="0 0 48 72">'
    '<g id="layer-body"><rect x="8" y="24" width="32" height="40" rx="6" fill="#3c5a9a"/>'
    '<circle cx="24" cy="16" r="12" fill="#f0c8a8"/></g>'
    '<g id="layer-eyes"><circle cx="19" cy="16" r="2" fill="#1a1426"/>'
    '<circle cx="29" cy="16" r="2" fill="#1a1426"/></g></svg>'
)


def test_svg_to_pixel_art_writes_a_layered_sprite() -> None:
    res = vector_art.svg_to_pixel_art(SVG, "vec_hero.aseprite", 48, 72, colors=8)
    assert res["size"] == [48, 72]
    assert res["layers"] == ["body", "eyes", "outline"]
    assert res["status"].startswith("TECHNICAL_PASS only")
    info = get_sprite_info("vec_hero.aseprite")
    assert [layer["name"] for layer in info["layers"]] == ["body", "eyes", "outline"]
    assert info["width"] == 48 and info["height"] == 72


def test_svg_to_pixel_art_is_no_clobber() -> None:
    vector_art.svg_to_pixel_art(SVG, "vec_twice.aseprite", 48, 72)
    with pytest.raises(Exception, match="already exists"):
        vector_art.svg_to_pixel_art(SVG, "vec_twice.aseprite", 48, 72)
    vector_art.svg_to_pixel_art(SVG, "vec_twice.aseprite", 48, 72, overwrite=True)


def test_refused_svg_creates_no_file(tmp_path) -> None:
    with pytest.raises(ValidationFailed):
        vector_art.svg_to_pixel_art("<svg xmlns='http://www.w3.org/2000/svg'><script/></svg>",
                                    "vec_bad.aseprite", 32, 32)
    from aseprite_mcp.core import config
    assert not config.resolve("vec_bad.aseprite").exists()


def test_image_to_pixel_art_reads_a_workspace_png() -> None:
    vector_art.svg_to_pixel_art(SVG, "vec_src.aseprite", 48, 72)
    export_png("vec_src.aseprite", "vec_src.png")
    res = vector_art.image_to_pixel_art("vec_src.png", "vec_from_png.aseprite", 32, 48, colors=8)
    assert res["size"] == [32, 48] and res["layers"] == ["art", "outline"]
    with pytest.raises(Exception, match="No such image"):
        vector_art.image_to_pixel_art("vec_missing.png", "vec_x.aseprite", 32, 48)


def test_compare_with_reference_returns_both_panels() -> None:
    vector_art.svg_to_pixel_art(SVG, "vec_cmp.aseprite", 48, 72)
    export_png("vec_cmp.aseprite", "vec_cmp_ref.png")
    img = vector_art.compare_with_reference("vec_cmp.aseprite", "vec_cmp_ref.png", height=200)
    import io
    sheet = Image.open(io.BytesIO(img.data))
    assert sheet.height == 244 and sheet.width > 200
    with pytest.raises(ValidationFailed, match="outside"):
        vector_art.compare_with_reference("vec_cmp.aseprite", "vec_cmp_ref.png",
                                          reference_box=[0, 0, 999, 999])
    with pytest.raises(ValidationFailed, match="frame 2"):
        vector_art.compare_with_reference("vec_cmp.aseprite", "vec_cmp_ref.png", frame=2)
