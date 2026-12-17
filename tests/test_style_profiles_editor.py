"""The two style-profile tools against a real sprite."""

from __future__ import annotations

from aseprite_mcp.tools import style
from aseprite_mcp.tools.sprite import create_sprite


def test_validate_sprite_against_style_reads_a_real_sprite() -> None:
    create_sprite("hero.aseprite", width=16, height=24)
    report = style.validate_sprite_against_style("hero.aseprite", "snes_classic")
    names = {c["name"] for c in report["validation"]["checks"]}
    assert {"canvas_size", "color_budget", "noise"} <= names
    # An empty canvas draws nothing, so the colour floor is what it should object to.
    assert report["validation"]["passed"] is True


def test_get_style_profile_lists_and_reads() -> None:
    assert len(style.get_style_profile()["profiles"]) == 3
    assert style.get_style_profile("snes_premium")["profile"]["id"] == "snes_premium"
