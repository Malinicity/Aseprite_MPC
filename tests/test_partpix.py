"""Sprites from hand-placed parts: the pure core (no Aseprite)."""

from __future__ import annotations

import json

import pytest

from aseprite_mcp.core import partpix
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
