"""The vector-art tools against a real Aseprite: SVG in, layered sprite out, compared."""

from __future__ import annotations

import re

import pytest
from PIL import Image

from aseprite_mcp.core.errors import ValidationFailed
from aseprite_mcp.tools import vector_art
from aseprite_mcp.tools.export import export_png
from aseprite_mcp.tools.export_presets import export_godot_spriteframes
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


def test_compose_sprite_parts_writes_the_parts_as_layers() -> None:
    parts = [
        {"name": "legs", "x": 4, "y": 10, "rows": ["aa..aa", "aa..aa"]},
        {"name": "body", "x": 4, "y": 4, "rows": ["aaaaaa"] * 6},
        {"name": "eyes", "dots": [[5, 6], [8, 6]], "color": "b"},
    ]
    palette = {"a": "#3a8a4a", "b": "#ffd020"}
    res = vector_art.compose_sprite_parts(parts, palette, "parts_blob.aseprite", 16, 16)
    assert res["layers"] == ["legs", "body", "eyes"] and res["size"] == [16, 16]
    info = get_sprite_info("parts_blob.aseprite")
    assert [layer["name"] for layer in info["layers"]] == ["legs", "body", "eyes"]
    export_png("parts_blob.aseprite", "parts_blob.png")
    from aseprite_mcp.core import config
    with Image.open(config.resolve("parts_blob.png")) as img:
        rgba = img.convert("RGBA")
        assert rgba.getpixel((5, 6)) == (255, 208, 32, 255)
        assert rgba.getpixel((3, 6)) == (20, 10, 18, 255)          # the body's own line
        assert rgba.getpixel((0, 0))[3] == 0
    with pytest.raises(Exception, match="already exists"):
        vector_art.compose_sprite_parts(parts, palette, "parts_blob.aseprite", 16, 16)


def test_refused_parts_create_no_file() -> None:
    with pytest.raises(ValidationFailed):
        vector_art.compose_sprite_parts([{"rows": ["z"]}], {"a": "#fff000"}, "parts_bad.aseprite", 16, 16)
    from aseprite_mcp.core import config
    assert not config.resolve("parts_bad.aseprite").exists()


def test_make_rpg_character_writes_a_layered_character_and_its_parts() -> None:
    res = vector_art.make_rpg_character("kit_elf.aseprite", race="elf", gender="female",
                                        role="ranger", include_parts=True)
    assert res["size"] == [40, 52] and {"legs", "body", "face", "hair", "weapon"} <= set(res["layers"])
    again = vector_art.compose_sprite_parts(res["parts"], res["parts_palette"], "kit_elf_again.aseprite",
                                            40, 52, ink=res["ink"])
    assert again["layers"] == res["layers"] and again["palette"] == res["palette"]
    tall = vector_art.make_rpg_character("kit_tall.aseprite", race="orc", proportions="tall")
    assert tall["size"] == [48, 68]
    with pytest.raises(ValidationFailed):
        vector_art.make_rpg_character("kit_bad.aseprite", race="dragon")


def test_compose_sprite_parts_writes_tagged_animation_frames() -> None:
    parts = [
        {"name": "legs", "x": 4, "y": 10, "rows": ["aa..aa", "aa..aa"]},
        {"name": "body", "x": 4, "y": 4, "rows": ["aaaaaa"] * 6},
    ]
    res = vector_art.compose_sprite_parts(
        parts, {"a": "#3a8a4a"}, "parts_walk.aseprite", 16, 16,
        animations={"idle": [{"duration": 200}, {"move": {"body": [0, 1]}}],
                    "walk": [{"move": {"legs": [1, 0]}}]})
    assert res["frames"] == 3 and res["tags"] == {"idle": [1, 2], "walk": [3, 3]}
    info = get_sprite_info("parts_walk.aseprite")
    assert [f["duration"] for f in info["frames"]] == [0.2, 0.12, 0.12]
    assert [t["name"] for t in info["tags"]] == ["idle", "walk"]
    assert [layer["name"] for layer in info["layers"]] == ["legs", "body"]
    export_png("parts_walk.aseprite", "parts_walk_2.png", frame=2)
    from aseprite_mcp.core import config
    with Image.open(config.resolve("parts_walk_2.png")) as img:
        rgba = img.convert("RGBA")
        assert rgba.getpixel((5, 3))[3] == 0                       # the body came down one row
        assert rgba.getpixel((5, 5)) == (58, 138, 74, 255)


def test_play_once_stops_an_action_and_leaves_the_rest_looping() -> None:
    parts = [{"name": "body", "x": 4, "y": 4, "rows": ["aaaa", "aaaa", "aaaa"]}]
    moves = {"idle": [{}, {"move": {"body": [0, 1]}}], "attack": [{}, {"move": {"body": [-1, 0]}}]}
    vector_art.compose_sprite_parts(parts, {"a": "#3a8a4a"}, "once.aseprite", 16, 16,
                                    animations=moves, play_once=["attack"])
    export_godot_spriteframes("once.aseprite", "once.tres")
    from aseprite_mcp.core import config
    text = config.resolve("once.tres").read_text(encoding="utf-8")
    loops = {name: loop for loop, name in re.findall(r'"loop": (true|false),\s*"name": &"(\w+)"', text)}
    assert loops == {"idle": "true", "attack": "false"}


def test_play_once_refuses_a_name_that_is_not_an_animation() -> None:
    parts = [{"name": "body", "x": 4, "y": 4, "rows": ["aaaa", "aaaa"]}]
    for animations in (None, {"idle": [{}]}):
        with pytest.raises(ValidationFailed, match="atack"):
            vector_art.compose_sprite_parts(parts, {"a": "#3a8a4a"}, "once_bad.aseprite", 16, 16,
                                            animations=animations, play_once=["atack"])


def test_make_rpg_character_animated_writes_idle_and_walk() -> None:
    res = vector_art.make_rpg_character("kit_walk.aseprite", race="catfolk", role="ranger", view="side",
                                        animate=True, include_parts=True)
    assert set(res["tags"]) == {"idle", "walk"} and res["stats"]["clipped_pixels"] == 0
    info = get_sprite_info("kit_walk.aseprite")
    assert [t["name"] for t in info["tags"]] == ["idle", "walk"]
    assert len(info["frames"]) == res["frames"]
    again = vector_art.compose_sprite_parts(res["parts"], res["parts_palette"], "kit_walk_again.aseprite",
                                            40, 52, ink=res["ink"], animations=res["animations"])
    assert again["tags"] == res["tags"] and again["palette"] == res["palette"]
