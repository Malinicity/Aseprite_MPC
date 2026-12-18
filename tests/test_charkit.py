"""The RPG character kit: every option builds a whole, distinct figure (no Aseprite)."""

from __future__ import annotations

import itertools

import pytest

from aseprite_mcp.core import charkit, charkit_anim, partpix
from aseprite_mcp.core.errors import ValidationFailed


def _art(**kw):
    parts, palette = charkit.build(**kw)
    width, height = charkit.canvas(kw.get("proportions", "chibi"))
    return partpix.compose(parts, width, height, palette, ink=charkit.INK)


@pytest.mark.parametrize("race", sorted(charkit.RACES))
@pytest.mark.parametrize("proportions", charkit.PROPORTIONS)
def test_every_race_gender_class_and_view_fits_the_canvas(proportions: str, race: str) -> None:
    for gender, role, view in itertools.product(charkit.GENDERS, charkit.ROLES, charkit.VIEWS):
        art = _art(race=race, gender=gender, role=role, view=view, proportions=proportions)
        assert art.stats["clipped_pixels"] == 0, (gender, role, view)
        assert {"legs", "body", "face"} <= set(art.layers)


@pytest.mark.parametrize("proportions", charkit.PROPORTIONS)
def test_every_hair_style_builds_in_every_view(proportions: str) -> None:
    for hair, view in itertools.product(charkit.HAIR_STYLES, charkit.VIEWS):
        art = _art(hair=hair, view=view, proportions=proportions)
        assert art.stats["clipped_pixels"] == 0, (hair, view)


@pytest.mark.parametrize("proportions", charkit.PROPORTIONS)
def test_races_and_genders_have_their_own_silhouettes(proportions: str) -> None:
    shapes = {}
    for race, gender in itertools.product(charkit.RACES, charkit.GENDERS):
        shapes[race, gender] = frozenset(_art(race=race, gender=gender, proportions=proportions).flatten())
    assert len(set(shapes.values())) == len(shapes)

    def top(race: str) -> int:
        return min(y for _, y in _art(race=race, hair="short", proportions=proportions).flatten())

    assert top("elf") < top("human") < top("halfling")


def test_tall_figures_are_taller_than_chibi_ones() -> None:
    def height(proportions: str) -> int:
        ys = [y for _, y in _art(proportions=proportions).flatten()]
        return max(ys) - min(ys)

    assert height("tall") > height("chibi") + 8


def test_colors_change_pixels_but_not_the_shape() -> None:
    plain, tinted = _art().flatten(), _art(hair_color="blue", cloth="crimson", skin="deep").flatten()
    assert set(plain) == set(tinted) and plain != tinted


@pytest.mark.parametrize("kw", [{"race": "dragon"}, {"gender": "x"}, {"role": "bard"}, {"view": "top"},
                                {"hair": "mohawk"}, {"hair_color": "teal"}, {"skin": "gold"},
                                {"cloth": "plaid"}, {"eyes": "pink"}, {"proportions": "giant"}])
def test_unknown_options_are_refused(kw: dict) -> None:
    with pytest.raises(ValidationFailed):
        charkit.build(**kw)


def _animation(**kw):
    parts, palette = charkit.build(rig=True, **kw)
    width, height = charkit.canvas(kw.get("proportions", "chibi"))
    moves = charkit_anim.animations(parts, kw.get("view", "front"), kw.get("role", "villager"))
    return partpix.animate(parts, width, height, palette, moves, ink=charkit.INK)


def _frames(anim, tag: str) -> list:
    first, last = next((a, b) for name, a, b in anim.tags if name == tag)
    return [art for _, art in anim.frames[first - 1:last]]


@pytest.mark.parametrize("race", sorted(charkit.RACES))
@pytest.mark.parametrize("proportions", charkit.PROPORTIONS)
def test_every_figure_animates_inside_the_canvas_from_its_own_rest_pose(proportions: str, race: str) -> None:
    for gender, role, view in itertools.product(charkit.GENDERS, charkit.ROLES, charkit.VIEWS):
        kw = {"race": race, "gender": gender, "role": role, "view": view, "proportions": proportions}
        anim = _animation(**kw)
        assert anim.clipped == 0, kw
        assert [name for name, _, _ in anim.tags] == ["idle", "walk"]
        assert anim.frames[0][1].flatten() == _art(**kw).flatten(), kw


@pytest.mark.parametrize("view", charkit.VIEWS)
@pytest.mark.parametrize("proportions", charkit.PROPORTIONS)
def test_a_walk_moves_and_always_keeps_a_foot_on_the_floor(proportions: str, view: str) -> None:
    for race, role in itertools.product(charkit.RACES, ("warrior", "mage")):
        anim = _animation(race=race, role=role, view=view, proportions=proportions)

        def feet(art) -> int:
            return max(y for name, px in art.layers.items() if name.startswith(("legs", "boot"))
                       for _, y in px)

        walk = _frames(anim, "walk")
        floor = feet(_frames(anim, "idle")[0])
        assert all(feet(art) >= floor for art in walk), (race, role)
        assert len({frozenset(art.flatten().items()) for art in walk}) >= 4, (race, role)


@pytest.mark.parametrize("proportions", charkit.PROPORTIONS)
def test_the_front_walk_lifts_one_foot_and_then_the_other(proportions: str) -> None:
    anim = _animation(proportions=proportions)

    def lowest(art, side: str) -> int:
        return max(y for name, px in art.layers.items() if name.startswith(f"legs-{side}") for _, y in px)

    walk = _frames(anim, "walk")
    assert any(lowest(a, "left") < lowest(a, "right") for a in walk)
    assert any(lowest(a, "right") < lowest(a, "left") for a in walk)


def test_one_idle_frame_blinks() -> None:
    idle = _frames(_animation(), "idle")
    shut = [art for art in idle if "eyes" not in art.layers]
    assert len(shut) == 1 and "lids" in shut[0].layers
    assert all("lids" not in art.layers for art in idle if "eyes" in art.layers)


@pytest.mark.parametrize("race", sorted(charkit.RACES))
@pytest.mark.parametrize("proportions", charkit.PROPORTIONS)
def test_what_is_held_never_covers_the_eyes(proportions: str, race: str) -> None:
    for gender, role, view in itertools.product(charkit.GENDERS, charkit.ROLES, ("front", "side")):
        anim = _animation(race=race, gender=gender, role=role, view=view, proportions=proportions)
        for number, (_, art) in enumerate(anim.frames, 1):
            covered = set(art.layers.get("eyes", {})) & set(art.layers.get("weapon", {}))
            assert not covered, (gender, role, view, number)
