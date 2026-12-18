"""Editor tests of the tile, scene and UI tools (they write .aseprite files)."""

from __future__ import annotations

import pytest

from aseprite_mcp.core.errors import ValidationFailed, WorkspaceError
from aseprite_mcp.tools import scene_art

PAL = ["#58c46c", "#2f8f5a", "#c8694b", "#8a3d2c", "#e8b090", "#1d1530", "#f6f0e2", "#4a2a24"]
TERRAIN = {"base": "#58c46c", "marks": [{"color": "#2f8f5a", "shape": "tuft", "count": 4}],
           "rim": ["#1d1530", "#2f8f5a"], "lip": "#e8b090", "shadow": "#8a3d2c",
           "inset": 3, "rounding": 3, "fringe": 1}
SPRITE = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 12 14">'
          '<circle cx="6" cy="7" r="5" fill="#2f8f5a"/></svg>')


def test_autotile_atlas_and_lookup(tmp_path_factory):
    r = scene_art.autotile_blob47("sceneat_a.aseprite", TERRAIN, PAL, 16, overwrite=True)
    assert r["size"] == [128, 96] and r["layers"] == ["tiles"]
    assert len(r["tiles"]) == 47 and len(r["lookup"]) == 256
    assert r["lookup"][255] == r["tiles"]["255"]["index"]
    assert set(r["palette"]) <= set(PAL)


def test_compose_scene_is_two_layers_on_a_closed_palette():
    props = {"S": {"svg": SPRITE, "width": 12, "height": 14, "foot": [6, 12]}}
    r = scene_art.compose_scene(
        "scenesc_a.aseprite", ["....", ".GG.", ".GGS", "...."], PAL,
        {"base": "#c8694b"}, {"G": TERRAIN}, props,
        decor=[{"prop": "S", "on": None, "density": 0.2, "seed": 1}], prop_shadow="#4a2a24",
        overwrite=True)
    assert r["layers"] == ["ground", "props"] and r["size"] == [64, 64]
    assert r["palette_closed"] is True


@pytest.mark.parametrize("kwargs", [
    {"rows": ["..", "."]},
    {"rows": ["?"]},
    {"rows": ["G"], "terrains": {"G": {"base": "#fff", "nope": 1}}},
    {"rows": ["."], "props": {"S": {"svg": SPRITE, "width": 12, "height": 14, "foot": [30, 2]}}},
    {"rows": ["."], "decor": [{"prop": "S", "on": None, "density": 0.1}]},
])
def test_compose_scene_refuses_bad_input_without_writing(kwargs):
    kwargs = {"palette": PAL, "base": {"base": "#58c46c"}, **kwargs}
    with pytest.raises(ValidationFailed):
        scene_art.compose_scene("scenesc_bad.aseprite", overwrite=True, **kwargs)


def test_compose_scene_refuses_unsafe_svg():
    props = {"S": {"svg": "<svg xmlns='http://www.w3.org/2000/svg'><script/></svg>",
                   "width": 12, "height": 14, "foot": [6, 12]}}
    with pytest.raises(ValidationFailed):
        scene_art.compose_scene("scenesc_unsafe.aseprite", ["S"], PAL, {"base": "#58c46c"},
                                props=props, overwrite=True)


def test_no_clobber():
    scene_art.make_ui_panel("sceneui_a.aseprite", 40, 30, _COLORS, overwrite=True)
    with pytest.raises(WorkspaceError):
        scene_art.make_ui_panel("sceneui_a.aseprite", 40, 30, _COLORS)


_COLORS = {"fill": "#8a5a3c", "border": "#b0784f", "light": "#e8b090", "shade": "#4a2a24",
           "ink": "#1d1530"}


def test_ui_panel_with_slots_reports_its_nine_slice():
    r = scene_art.make_ui_panel("sceneui_b.aseprite", 80, 60, _COLORS, radius=3, studs=True,
                                slots={"columns": 3, "rows": 2, "size": 14, "gap": 2,
                                       "left": 8, "top": 8}, overwrite=True)
    assert r["size"] == [80, 60] and r["nine_slice"]["margin"] == 6


def test_ui_panel_validation():
    with pytest.raises(ValidationFailed):
        scene_art.make_ui_panel("sceneui_c.aseprite", 8, 8, _COLORS)
    with pytest.raises(ValidationFailed):
        scene_art.make_ui_panel("sceneui_c.aseprite", 40, 30, {"fill": "#000000"})
