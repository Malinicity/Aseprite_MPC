"""The finished art that ships with the server must keep composing, and keep its level."""

from __future__ import annotations

import json

import pytest

from aseprite_mcp.core import partpix
from aseprite_mcp.core.errors import ValidationFailed
from aseprite_mcp.core.skill_data import skill_root
from aseprite_mcp.tools import scene_art, vector_art

TEMPLATES = skill_root() / "templates"
FIGURES = ["monster-stone-golem", "monster-root-wolf", "monster-glass-scorpion", "character-side-walk",
           "character-front-idle"]
SCENES = ["scene-forest-night", "scene-desert-altar"]
INK = (10, 11, 18)


def _load(name: str) -> dict:
    return json.loads((TEMPLATES / f"{name}.json").read_text(encoding="utf-8"))


@pytest.mark.pure
@pytest.mark.parametrize("name", sorted(scene_art._kit()))
def test_every_kit_prop_composes_inside_its_canvas(name) -> None:
    spec = scene_art._from_kit({"kit": name}, "P")
    prop = scene_art._prop(spec, "P", [], INK)
    assert (prop.pixels[..., 3] > 0).sum() > 8


@pytest.mark.pure
def test_the_docstring_names_the_whole_kit() -> None:
    doc = scene_art.compose_scene.__doc__ or ""
    assert {n for n in scene_art._kit() if n not in doc and n.rsplit("-", 1)[0] not in doc} == set()


@pytest.mark.pure
def test_a_kit_prop_is_recoloured_and_shaded() -> None:
    plain, red, dark = (scene_art._prop(scene_art._from_kit({"kit": "rock-sand", **extra}, "P"), "P", [], INK)
                        for extra in ({}, {"materials": {"abcdef": "#b03030"}}, {"shade": 0.4}))
    assert (plain.pixels[..., 3] == red.pixels[..., 3]).all()
    assert (plain.pixels != red.pixels).any()
    assert dark.pixels[..., 0].sum() < plain.pixels[..., 0].sum() * 0.6


@pytest.mark.pure
@pytest.mark.parametrize("spec", [{"kit": "castle"}, {"kit": "fern", "materials": {"zz": "#ffffff"}},
                                  {"kit": "fern", "svg": "<svg/>"}])
def test_bad_kit_props_are_refused(spec) -> None:
    with pytest.raises(ValidationFailed):
        scene_art._from_kit(spec, "P")


@pytest.mark.pure
def test_a_large_flat_part_is_reported_and_a_modelled_one_is_not() -> None:
    square = {"poly": [[0, 0], [19, 0], [19, 19], [0, 19]], "color": "3"}
    ramp = {"1234": "#607080"}
    flat = partpix.compose([square], 24, 24, {}, materials=ramp, offset=(2, 2))
    worked = partpix.compose([{**square, "surface": {"kind": "stone"}}], 24, 24, {}, materials=ramp,
                             offset=(2, 2))
    assert flat.stats["flat_parts"] == [0] and any("surface" in w for w in flat.stats["warnings"])
    assert worked.stats["flat_parts"] == [] and not worked.stats["warnings"]


@pytest.mark.parametrize("name", FIGURES)
def test_figure_templates_go_through_the_tool(name) -> None:
    result = vector_art.compose_sprite_parts(output=f"templates/{name}.aseprite", overwrite=True,
                                             **_load(name))
    assert {t for t in ("idle", "walk") if t in json.dumps(result)} == {"idle", "walk"}


@pytest.mark.parametrize("name", SCENES)
def test_scene_templates_go_through_the_tool_without_warnings(name) -> None:
    result = scene_art.compose_scene(output=f"templates/{name}.aseprite", overwrite=True, **_load(name))
    assert result["palette_closed"] and 40 <= len(result["palette"]) <= 64
    assert result["warnings"] == []
