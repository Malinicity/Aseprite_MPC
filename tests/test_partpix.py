"""Sprites from hand-placed parts: the pure core (no Aseprite)."""

from __future__ import annotations

import json

import pytest

from aseprite_mcp.core import finish, partpix, ramps
from aseprite_mcp.core.errors import ValidationFailed
from aseprite_mcp.core.skill_data import skill_root

PAL = {"a": "#3a8a4a", "b": "#8fd06c"}
INK = (20, 10, 18)
GREEN = (58, 138, 74)
LIGHT = (143, 208, 108)


def _flat(art) -> dict:
    return art.flatten()


def test_a_part_is_closed_by_a_line_on_its_four_sides() -> None:
    art = partpix.compose([{"x": 2, "y": 2, "rows": ["aa"]}], 8, 8, PAL)
    pixels = _flat(art)
    assert pixels[(2, 2)] == pixels[(3, 2)] == GREEN
    assert {k for k, c in pixels.items() if c == INK} == {(1, 2), (4, 2), (2, 1), (3, 1), (2, 3), (3, 3)}


def test_a_later_part_draws_its_line_over_an_earlier_one() -> None:
    art = partpix.compose([{"name": "torso", "x": 1, "y": 1, "rows": ["aaaa"] * 4},
                           {"name": "arm", "x": 3, "y": 2, "rows": ["bb", "bb"]}], 10, 10, PAL)
    assert list(art.layers) == ["torso", "arm"]
    pixels = _flat(art)
    assert pixels[(3, 2)] == LIGHT and pixels[(2, 2)] == INK and pixels[(1, 2)] == GREEN


def test_outline_can_be_switched_off_and_dots_have_none() -> None:
    art = partpix.compose([{"x": 1, "y": 1, "rows": ["a"], "outline": False},
                           {"dots": [[4, 4], [5, 5, 2, 1]], "color": "b"}], 9, 9, PAL)
    assert set(_flat(art)) == {(1, 1), (4, 4), (5, 5), (6, 5)}


def test_a_line_part_has_the_asked_width() -> None:
    art = partpix.compose([{"line": [[2, 6], [12, 6]], "color": "a", "width": 3,
                            "outline": False}], 16, 16, PAL)
    assert {y for _, y in _flat(art)} == {5, 6, 7}


def test_names_group_consecutive_parts_and_a_returning_name_goes_on_top() -> None:
    art = partpix.compose([{"name": "a1", "rows": ["a"]}, {"rows": ["b"], "x": 4},
                           {"name": "a2", "rows": ["a"], "y": 4}, {"name": "a1", "rows": ["b"]}],
                          12, 12, PAL, offset=(2, 2))
    assert list(art.layers) == ["a1", "a2", "a1-2"]
    assert _flat(art)[(2, 2)] == LIGHT


def test_the_offset_makes_margin_and_cut_pixels_are_reported() -> None:
    cut = partpix.compose([{"rows": ["aa"]}], 8, 8, PAL)
    assert cut.stats["clipped_pixels"] > 0 and cut.stats["warnings"]
    whole = partpix.compose([{"rows": ["aa"]}], 8, 8, PAL, offset=(2, 2))
    assert whole.stats["clipped_pixels"] == 0 and not whole.stats["warnings"]


def test_k_is_the_line_colour_unless_the_palette_gives_it() -> None:
    art = partpix.compose([{"x": 2, "y": 2, "rows": ["k"]}], 8, 8, {"a": "#000000"}, ink="#203040")
    assert set(_flat(art).values()) == {(32, 48, 64)}
    art = partpix.compose([{"x": 2, "y": 2, "rows": ["k"], "outline": False}], 8, 8, {"k": "#ff0000"})
    assert _flat(art)[(2, 2)] == (255, 0, 0)


@pytest.mark.parametrize("parts, kw", [
    ([], {}),
    ([{"rows": ["z"]}], {}),
    ([{"rows": ["a"], "line": [[0, 0], [1, 1]]}], {}),
    ([{"x": 1}], {}),
    ([{"rows": ["a"], "colour": "a"}], {}),
    ([{"line": [[0, 0]], "color": "a"}], {}),
    ([{"line": [[0, 0], [1, 1]]}], {}),
    ([{"line": [[0, 0], [1, 1]], "color": "a", "width": 40}], {}),
    ([{"dots": [[1]], "color": "a"}], {}),
    ([{"dots": [[1, 1, 0, 1]], "color": "a"}], {}),
    ([{"rows": ["a"], "outline": "yes"}], {}),
    ([{"rows": ["a"], "x": 1.5}], {}),
    ([{"rows": ["a"], "name": ""}], {}),
    ([{"rows": ["a"], "x": 200}], {}),
    ([{"rows": ["a"]}], {"offset": (1,)}),
])
def test_bad_parts_are_refused(parts: list, kw: dict) -> None:
    with pytest.raises(ValidationFailed):
        partpix.compose(parts, 16, 16, PAL, **kw)


@pytest.mark.parametrize("palette", [{}, {"ab": "#fff000"}, {".": "#fff000"}, {"a": "green-ish"}])
def test_bad_palettes_are_refused(palette: dict) -> None:
    with pytest.raises(ValidationFailed):
        partpix.compose([{"rows": ["a"]}], 16, 16, palette)


def test_canvas_limits() -> None:
    with pytest.raises(ValidationFailed):
        partpix.compose([{"rows": ["a"]}], 3, 16, PAL)
    with pytest.raises(ValidationFailed):
        partpix.compose([{"rows": ["a"]}], 16, 257, PAL)


def test_a_polygon_is_filled_including_its_corners() -> None:
    art = partpix.compose([{"poly": [[2, 2], [6, 2], [6, 5], [2, 5]], "color": "a", "outline": False}],
                          10, 10, PAL)
    assert set(_flat(art)) == {(x, y) for x in range(2, 7) for y in range(2, 6)}


def test_planes_repaint_inside_the_part_and_never_leave_it() -> None:
    art = partpix.compose([{"x": 2, "y": 2, "rows": ["aaaa"] * 3, "outline": False,
                            "planes": [{"poly": [[-3, -3], [1, -3], [1, 6], [-3, 6]], "color": "b"}]}],
                          10, 10, PAL)
    pixels = _flat(art)
    assert set(pixels) == {(x, y) for x in range(2, 6) for y in range(2, 5)}
    assert pixels[(2, 2)] == pixels[(3, 4)] == LIGHT and pixels[(4, 3)] == GREEN


def test_grain_is_repeatable_sparse_and_never_side_by_side() -> None:
    part = {"rows": ["a" * 20] * 20, "outline": False, "grain": {"color": "b", "every": 6}}
    first = _flat(partpix.compose([part], 24, 24, PAL))
    assert first == _flat(partpix.compose([part], 24, 24, PAL))
    dots = {k for k, c in first.items() if c == LIGHT}
    assert 20 < len(dots) < 120
    assert not any((x + 1, y) in dots or (x, y + 1) in dots for x, y in dots)
    none = partpix.compose([{**part, "grain": {"color": "b", "every": 2, "on": ["b"]}}], 24, 24, PAL)
    assert set(_flat(none).values()) == {GREEN}


def _blobs(cells: set) -> list[set]:
    """Groups of pixels that touch, diagonals included."""
    left, out = set(cells), []
    while left:
        stack, blob = [left.pop()], set()
        while stack:
            x, y = stack.pop()
            blob.add((x, y))
            near = {(x + i, y + j) for i in (-1, 0, 1) for j in (-1, 0, 1)} & left
            left -= near
            stack.extend(near)
        out.append(blob)
    return out


def test_a_grain_motif_is_stamped_whole_repeatable_and_apart() -> None:
    part = {"rows": ["a" * 30] * 24, "outline": False,
            "grain": {"rows": ["bb", ".b"], "every": 6, "seed": 2}}
    first = _flat(partpix.compose([part], 32, 26, PAL))
    assert first == _flat(partpix.compose([part], 32, 26, PAL))
    copies = _blobs({k for k, c in first.items() if c == LIGHT})
    assert len(copies) >= 8
    for blob in copies:
        x, y = min(blob)
        assert blob == {(x, y), (x + 1, y), (x + 1, y + 1)}, "a motif was cut or merged"


def test_a_grain_motif_keeps_its_tones_and_stays_on_the_tone_it_names() -> None:
    palette = {**PAL, "c": "#102030"}
    part = {"rows": ["a" * 12 + "b" * 12] * 16, "outline": False,
            "grain": {"rows": ["cb"], "every": 3, "on": ["a"]}}
    pixels = _flat(partpix.compose([part], 30, 20, palette))
    dark = {k for k, c in pixels.items() if c == (16, 32, 48)}
    assert dark and all(x < 12 for x, _ in dark)
    assert all(pixels[(x + 1, y)] == LIGHT for x, y in dark), "the second tone of the motif"
    assert set(pixels) == {(x, y) for x in range(24) for y in range(16)}, "left its part"


def test_a_coloured_line_and_a_keyline_keep_black_outside() -> None:
    parts = [{"name": "torso", "x": 1, "y": 1, "rows": ["aaaa"] * 4},
             {"name": "arm", "x": 3, "y": 2, "rows": ["aaaa"] * 2, "outline": "b"}]
    art = partpix.compose(parts, 12, 12, PAL, keyline=True)
    pixels = _flat(art)
    assert list(art.layers) == ["torso", "arm", "keyline"]
    assert pixels[(2, 2)] == LIGHT                      # the arm's line, over the torso
    assert pixels[(7, 2)] == INK and pixels[(6, 1)] == INK      # outside: only the keyline
    assert INK not in {pixels[(x, y)] for x in range(1, 5) for y in range(1, 5)}


@pytest.mark.parametrize("part", [
    {"poly": [[0, 0], [1, 1]], "color": "a"},
    {"rows": ["a"], "outline": "z"},
    {"rows": ["a"], "planes": {"color": "a"}},
    {"rows": ["a"], "planes": [{"rows": ["a"], "name": "x"}]},
    {"rows": ["a"], "grain": {"color": "a", "every": 1}},
    {"rows": ["a"], "grain": {"color": "a", "on": ["z"]}},
    {"rows": ["a"], "grain": {"size": 2}},
    {"rows": ["a"], "grain": {"rows": ["z"]}},
    {"rows": ["a"], "grain": {"rows": []}},
    {"rows": ["a"], "grain": {"rows": ["a"], "color": "a"}},
    {"rows": ["a"], "grain": {"rows": ["." ]}},
])
def test_bad_planes_lines_and_grain_are_refused(part: dict) -> None:
    with pytest.raises(ValidationFailed):
        partpix.compose([part], 16, 16, PAL)


def test_the_shipped_monster_example_composes_whole() -> None:
    path = skill_root() / "templates" / "monster-parts-example.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    art = partpix.compose(data["parts"], data["width"], data["height"], data["palette"], ink=data["ink"],
                          offset=tuple(data["offset"]), keyline=data["keyline"])
    assert art.stats["clipped_pixels"] == 0
    assert {"tail", "coil-front", "neck", "head", "keyline"} <= set(art.layers)


_BODY = [
    {"name": "legs", "x": 4, "y": 12, "rows": ["aa..aa", "aa..aa"]},
    {"name": "body", "x": 3, "y": 4, "poly": [[0, 0], [7, 0], [7, 6], [0, 6]], "color": "a",
     "grain": {"color": "b", "every": 4}},
    {"dots": [[5, 6], [8, 6]], "color": "b"},
]
_PAL = {"a": "#3a8a4a", "b": "#ffd020"}


def _animate(animations: dict, **kw):
    return partpix.animate(_BODY, 20, 20, _PAL, animations, **kw)


def test_a_moved_group_is_the_same_pixels_shifted_grain_included() -> None:
    anim = _animate({"idle": [{}, {"move": {"body": [1, -1]}}]})
    still, moved = (art.layers["body"] for _, art in anim.frames)
    assert moved == {(x + 1, y - 1): c for (x, y), c in still.items()}
    assert anim.frames[0][1].layers["legs"] == anim.frames[1][1].layers["legs"]


def test_a_part_without_a_name_moves_with_the_group_it_joined() -> None:
    anim = _animate({"idle": [{"move": {"body": [2, 0]}}]})
    assert anim.frames[0][1].layers["body"][(10, 6)] == (255, 208, 32)      # the eye at 8, moved


def test_a_hidden_group_is_absent_only_in_its_frame() -> None:
    anim = _animate({"blink": [{}, {"hide": ["legs"]}]})
    assert anim.layers == ["legs", "body"]
    assert "legs" in anim.frames[0][1].layers and "legs" not in anim.frames[1][1].layers


def test_tags_cover_their_own_frames_with_their_durations() -> None:
    anim = _animate({"idle": [{"duration": 200}, {}], "walk": [{"duration": 90}]})
    assert anim.tags == [("idle", 1, 2), ("walk", 3, 3)]
    assert [ms for ms, _ in anim.frames] == [200, 120, 90]


def test_the_keyline_follows_every_frame() -> None:
    anim = _animate({"walk": [{}, {"move": {"body": [3, 0], "legs": [3, 0]}}]}, keyline=True)
    assert anim.layers[-1] == "keyline"
    first, second = (art.layers["keyline"] for _, art in anim.frames)
    assert set(second) == {(x + 3, y) for x, y in first}


@pytest.mark.parametrize("animations", [
    {},
    {"idle": []},
    {"idle": [{"move": {"tail": [1, 0]}}]},
    {"idle": [{"hide": ["tail"]}]},
    {"idle": [{"shift": 1}]},
    {"idle": [{"duration": 5}]},
    {"idle": [{"move": {"body": [1]}}]},
    {"": [{}]},
])
def test_bad_animations_are_refused(animations: dict) -> None:
    with pytest.raises(ValidationFailed):
        _animate(animations)


# --- materials, coloured outlines, contact shadows and the finish report


def _tone(colour) -> float:
    return ramps.to_oklab(colour)[0]


def test_a_material_gives_its_keys_a_ramp_from_dark_to_light_with_shifted_hue() -> None:
    table = partpix.material_colours({"12345": "#3f6fa0"})
    tones = [table.colours[k] for k in "12345"]
    assert [_tone(c) for c in tones] == sorted(_tone(c) for c in tones)
    assert (63, 111, 160) in tones
    # blue minus red, relative to lightness: the light end is warmer than the dark end
    assert ramps.to_oklab(tones[-1])[2] > ramps.to_oklab(tones[2])[2]
    assert _tone(table.lines["3"]) < 0.3


def test_a_material_can_list_its_own_colours() -> None:
    table = partpix.material_colours({"ab": ["#102030", "#8090a0"]})
    assert table.colours == {"a": (16, 32, 48), "b": (128, 144, 160)}


@pytest.mark.parametrize("bad", [{"": "#ffffff"}, {"aa": "#ffffff"}, {"a.": "#ffffff"}, {"ab": ["#ffffff"]},
                                 {"ab": "#fff000", "bc": "#000fff"}, [], {"ab": 3}, {"k1": "#ffffff"}])
def test_bad_materials_are_refused(bad) -> None:
    with pytest.raises(ValidationFailed):
        partpix.compose([{"rows": ["a"], "x": 2, "y": 2}], 8, 8, {"a": "#445566"}, materials=bad)


def test_a_material_key_may_not_repeat_a_palette_key() -> None:
    with pytest.raises(ValidationFailed):
        partpix.compose([{"rows": ["a"], "x": 2, "y": 2}], 8, 8, PAL, materials={"ab": "#445566"})


@pytest.mark.parametrize("keyline", [False, True])
def test_material_outlines_are_tinted_on_the_lit_side_and_ink_on_the_other(keyline) -> None:
    art = partpix.compose([{"x": 3, "y": 3, "rows": ["333"] * 3}], 10, 10, {}, keyline=keyline,
                          materials={"12345": "#3f6fa0"}, outline_style="material")
    pixels = _flat(art)
    line = partpix.material_colours({"12345": "#3f6fa0"}).lines["3"]
    assert line != INK
    assert pixels[(2, 4)] == pixels[(4, 2)] == line
    assert pixels[(6, 4)] == pixels[(4, 6)] == INK


def test_a_part_darkens_the_material_under_it_by_one_tone() -> None:
    parts = [{"name": "torso", "x": 2, "y": 2, "rows": ["33333333"] * 8},
             {"name": "arm", "x": 4, "y": 3, "rows": ["44", "44"]}]
    materials = {"12345": "#3f6fa0"}
    colours = partpix.material_colours(materials).colours
    plain = _flat(partpix.compose(parts, 14, 14, {}, materials=materials))
    cast = _flat(partpix.compose(parts, 14, 14, {}, materials=materials, contact_shadow=True))
    changed = {k for k in plain if plain[k] != cast[k]}
    assert changed and all(plain[k] == colours["3"] and cast[k] == colours["2"] for k in changed)
    assert all(y >= 5 for _, y in changed)


def test_the_finish_report_tells_a_flat_figure_from_a_worked_one() -> None:
    flat = {(x, y): LIGHT for x in range(20) for y in range(33)}
    report = finish.report(flat)
    assert report["height"] == 33 and report["outside"]
    assert any("placed" in line for line in report["fix"])
    assert finish.report({(0, 0): LIGHT})["fix"] == []          # too small to be judged


def test_compose_reports_the_finish() -> None:
    art = partpix.compose([{"x": 2, "y": 2, "rows": ["a" * 18] * 32}], 24, 38, PAL)
    assert art.stats["finish"]["fix"]


HAIR = {"abcde": "#7a5034"}
WOVEN = ["bdbdbdbd", "dbdbdbdb"] * 4


def _combed(part):
    return partpix.compose([part], 16, 16, {}, materials=HAIR, offset=(3, 3))


def test_strands_turn_a_woven_fill_into_clusters_inside_the_same_shape():
    plain = _combed({"rows": WOVEN})
    combed = _combed({"rows": WOVEN, "strands": {"on": "c", "from": [4, -2]}})
    assert set(plain.flatten()) == set(combed.flatten())
    assert combed.stats["finish"]["woven"] < plain.stats["finish"]["woven"] / 3
    assert _combed({"rows": WOVEN, "strands": {"on": "c", "from": [4, -2]}}).flatten() == combed.flatten()


def test_a_plane_shift_moves_tones_along_the_ramp_and_stops_at_its_ends():
    tones = partpix.material_colours(HAIR).colours
    art = _combed({"rows": ["ccc"], "planes": [{"dots": [[0, 0]], "shift": 1},
                                              {"dots": [[1, 0]], "shift": -8}]}).flatten()
    assert [art[(x, 3)] for x in (3, 4, 5)] == [tones["d"], tones["a"], tones["c"]]


@pytest.mark.parametrize("extra", [
    {"strands": {"on": "z", "from": [0, 0]}},
    {"strands": {"on": "c"}},
    {"strands": {"on": "c", "from": [0, 0], "angle": 3}},
    {"planes": [{"dots": [[0, 0]], "shift": 1, "color": "c"}]},
    {"planes": [{"rows": ["c"], "shift": 1}]},
])
def test_bad_strands_and_shifts_are_refused(extra):
    with pytest.raises(ValidationFailed):
        _combed({"rows": ["ccc"], **extra})


_RAMP = {"1234": ["#101820", "#304050", "#607080", "#a0b0c0"]}


@pytest.mark.parametrize("kind", ["stone", "crystal", "bark", "fur", "scales", "leaves", "needles", "smooth"])
def test_a_surface_models_a_part_with_the_tones_of_its_ramp(kind) -> None:
    part = {"poly": [[0, 0], [20, 0], [20, 20], [0, 20]], "color": "3", "surface": {"kind": kind, "seed": 2}}
    art = partpix.compose([part], 24, 24, {}, materials=_RAMP, offset=(2, 2))
    again = partpix.compose([part], 24, 24, {}, materials=_RAMP, offset=(2, 2))
    ramp = {(16, 24, 32), (48, 64, 80), (96, 112, 128), (160, 176, 192)}
    assert len(set(_flat(art).values()) & ramp) >= 3
    assert _flat(art) == _flat(again)


def test_a_limb_tapers_along_its_path() -> None:
    art = partpix.compose([{"limb": [[4, 10], [30, 10]], "widths": [9, 1], "color": "a", "outline": False}],
                          36, 20, PAL)
    tall = {x: sum(1 for k in _flat(art) if k[0] == x) for x in (6, 28)}
    assert tall[6] >= 7 and tall[28] <= 3


@pytest.mark.parametrize("part", [
    {"rows": ["33"], "surface": {"kind": "lava"}},
    {"rows": ["33"], "surface": {"kind": "stone", "size": 0}},
    {"rows": ["33"], "surface": "stone"},
    {"limb": [[0, 0]], "widths": [3], "color": "3"},
    {"limb": [[0, 0], [5, 5]], "widths": [0], "color": "3"},
])
def test_bad_surfaces_and_limbs_are_refused(part) -> None:
    with pytest.raises(ValidationFailed):
        partpix.compose([part], 16, 16, {}, materials=_RAMP)


def test_a_leaned_group_keeps_its_top_row_and_moves_its_bottom_row() -> None:
    parts = [{"name": "arm", "x": 8, "y": 2, "rows": ["a"] * 5}, {"x": 8, "y": 7, "rows": ["b"] * 4}]
    anim = partpix.animate(parts, 20, 20, PAL, {"walk": [{}, {"lean": {"arm": 3}}]})
    pixels = _flat(anim.frames[1][1])
    assert pixels[(8, 2)] == GREEN and pixels[(11, 10)] == LIGHT
    with pytest.raises(ValidationFailed):
        partpix.animate(parts, 20, 20, PAL, {"walk": [{"lean": {"arm": 1.5}}]})

def test_the_tinted_keyline_is_the_same_wherever_the_figure_stands() -> None:
    # inner corners touch two materials at once: the tint they take must not depend on the offset
    stairs = [{"name": "ab"[i % 2], "x": i * 2, "y": 20 - i * 2, "rows": [["22", "44"][i % 2]] * (i * 2 + 2)}
              for i in range(10)]
    seen = set()
    for dx in range(2, 30, 3):
        for dy in (3, 8, 17):
            art = partpix.compose(stairs, 60, 60, {}, offset=(dx, dy), keyline=True,
                                  materials={"12": "#3f6fa0", "34": "#a0522d"}, outline_style="material")
            seen.add(frozenset((x - dx, y - dy, c) for (x, y), c in art.layers["keyline"].items()))
    assert len(seen) == 1
