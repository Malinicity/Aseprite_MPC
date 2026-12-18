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


def test_compose_scene_takes_a_hand_drawn_pixel_map_prop():
    crate = {"map": ["oooo", "oddo", "oddo", "oooo"], "legend": {"o": "#1d1530", "d": "#e8b090"},
             "foot": [2, 3]}
    r = scene_art.compose_scene("scenesc_map.aseprite", ["..", ".C"], PAL, {"base": "#58c46c"},
                                props={"C": crate}, overwrite=True)
    assert r["layers"] == ["ground", "props"] and r["palette_closed"] is True


@pytest.mark.parametrize("prop", [
    {"map": ["oo"], "legend": {"o": "#1d1530"}},                                  # no foot
    {"map": ["oo"], "legend": {"..": "#1d1530"}, "foot": [0, 0]},                 # bad key
    {"map": ["oo"], "legend": {"o": "#1d1530"}, "foot": [0, 0], "svg": SPRITE},   # both routes
    {"map": ["ox"], "legend": {"o": "#1d1530"}, "foot": [0, 0]},                  # undefined key
])
def test_pixel_map_prop_refusals(prop):
    with pytest.raises(ValidationFailed):
        scene_art.compose_scene("scenesc_map_bad.aseprite", ["P"], PAL, {"base": "#58c46c"},
                                props={"P": prop}, overwrite=True)


def test_compose_scene_draws_ui_overlays_on_their_own_layer():
    legend = {"o": "#1d1530", "d": "#e8b090"}
    overlays = [
        {"type": "panel", "x": 2, "y": 2, "width": 40, "height": 30, "colors": _COLORS},
        {"type": "slots", "x": 6, "y": 8, "columns": 2, "rows": 1, "size": 10, "gap": 2,
         "fill": "#c8694b", "shade": "#8a3d2c"},
        {"type": "text", "x": 6, "y": 4, "text": "HP 12", "color": "#f6f0e2"},
        {"type": "sprite", "x": 8, "y": 10, "map": ["oo", "od"], "legend": legend},
    ]
    r = scene_art.compose_scene("scenesc_ui.aseprite", ["...."] * 3, PAL, {"base": "#58c46c"},
                                overlays=overlays, overwrite=True)
    assert r["layers"] == ["ground", "ui"] and r["palette_closed"] is True


@pytest.mark.parametrize("overlay", [
    {"type": "wat", "x": 0, "y": 0},
    {"type": "text", "x": 0, "y": 0, "text": "no@", "color": "#ffffff"},
    {"type": "text", "x": 0, "y": 0, "text": "", "color": "#ffffff"},
    {"type": "panel", "x": 0, "y": 0, "width": 4, "height": 4, "colors": _COLORS},
    {"type": "sprite", "x": 0, "y": 0, "map": ["ox"], "legend": {"o": "#000000"}},
    {"type": "slots", "x": 0, "y": 0, "fill": "#ffffff", "shade": "#000000", "extra": 1},
])
def test_overlay_refusals(overlay):
    with pytest.raises(ValidationFailed):
        scene_art.compose_scene("scenesc_ui_bad.aseprite", ["."], PAL, {"base": "#58c46c"},
                                overlays=[overlay], overwrite=True)


def test_placements_and_includes_through_the_tool():
    props = {"P": {"map": ["oo", "oo"], "legend": {"o": "#1d1530"}, "foot": [1, 1]}}
    terr = {"G": {**TERRAIN, "includes": "W"}, "W": {"base": "#4a2a24"}}
    r = scene_art.compose_scene("scenesc_pin.aseprite", ["GGG", "GWG", "GGG"], PAL,
                                {"base": "#c8694b"}, terr, props,
                                placements=[{"prop": "P", "x": 20, "y": 30}], order="GW",
                                overwrite=True)
    assert r["layers"] == ["ground", "props"]
    with pytest.raises(ValidationFailed):
        scene_art.compose_scene("scenesc_pin.aseprite", ["."], PAL, {"base": "#58c46c"},
                                props=props, placements=[{"prop": "Q", "x": 1, "y": 1}],
                                overwrite=True)


PART_PROP = {"parts": [{"rows": [".bc.", "abcd", ".ab."]}], "materials": {"abcd": "#6a7a90"},
             "width": 8, "height": 7, "offset": [2, 2], "foot": [4, 5]}


def test_part_props_lighting_and_a_chosen_palette():
    r = scene_art.compose_scene("scenesc_lit.aseprite", ["...", ".P.", "..."], [],
                                {"base": "#58c46c"}, props={"P": PART_PROP}, overwrite=True,
                                lighting={"ambient": "#7f93c8", "lights": [
                                    {"x": 24, "y": 24, "radius": 20, "color": "#ffb35c"}]})
    assert r["palette_closed"] and 4 < len(r["palette"]) <= 64
    assert "#58c46c" not in r["palette"]


@pytest.mark.parametrize("kwargs", [
    {"props": {"P": {**PART_PROP, "svg": "<svg/>"}}},
    {"props": {"P": {k: v for k, v in PART_PROP.items() if k != "foot"}}},
    {"props": {"P": {**PART_PROP, "foot": [50, 5]}}},
    {"lighting": {"sun": 1}},
    {"lighting": {"lights": [{"x": 1, "y": 1, "radius": 1}]}},
    {"props": {"P": {"svg": "<svg/>", "width": 8, "height": 8, "foot": [1, 1]}}},
])
def test_part_prop_and_lighting_refusals(kwargs):
    with pytest.raises(ValidationFailed):
        scene_art.compose_scene("scenesc_lit_bad.aseprite", ["."], [], {"base": "#58c46c"},
                                overwrite=True, **kwargs)


def test_map_marks_flat_props_and_cast_shadows():
    mark = {"map": [".a", "ab"], "legend": {"a": "#204030", "b": "#305040"}, "count": 3}
    r = scene_art.compose_scene("scenesc_cast.aseprite", ["...", "...", "..."], [],
                                {"base": "#58c46c", "marks": [mark]},
                                props={"P": PART_PROP, "Q": {**PART_PROP, "flat": True}}, overwrite=True,
                                placements=[{"prop": "P", "x": 20, "y": 20}, {"prop": "Q", "x": 34, "y": 34}],
                                lighting={"cast": {"color": "#8090b0", "fall": [0.4, 0.2]}})
    assert r["layers"] == ["ground", "props"]


@pytest.mark.parametrize("kwargs", [
    {"base": {"base": "#58c46c", "marks": [{"map": ["ax"], "legend": {"a": "#204030"}, "count": 1}]}},
    {"props": {"P": {**PART_PROP, "flat": "yes"}}},
    {"lighting": {"cast": {"fall": [9, 0]}}},
])
def test_bad_marks_flags_and_casts_are_refused(kwargs):
    with pytest.raises(ValidationFailed):
        scene_art.compose_scene("scenesc_cast_bad.aseprite", ["."], [], overwrite=True,
                                **{"base": {"base": "#58c46c"}, **kwargs})
