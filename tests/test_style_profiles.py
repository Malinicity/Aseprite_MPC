"""Style profiles: the numbers behind "SNES classic", "SNES premium" and "HD-2D".

Pure: the comparison is a function of measurements, so no Aseprite is needed.
"""

from __future__ import annotations

import pytest

from aseprite_mcp.core import style_profiles as sp
from aseprite_mcp.core.errors import ValidationFailed

pytestmark = pytest.mark.pure


def _info(width: int, height: int, tags: list[dict] | None = None, mode: str = "rgb") -> dict:
    return {"width": width, "height": height, "color_mode": mode, "tags": tags or []}


def _metrics(colors: int = 12, ramps: int = 4, isolated: int = 0) -> dict:
    return {"colors": colors, "ramps": ramps, "isolated_pixels": isolated}


def _failed(checks: list[dict], name: str) -> dict | None:
    return next((c for c in checks if c["name"] == name and not c["ok"]), None)


def test_every_profile_states_where_its_numbers_come_from() -> None:
    for profile in sp.PROFILES.values():
        kinds = {kind for kind, _ in profile.basis}
        assert kinds <= {sp.HARDWARE, sp.REFERENCE, sp.CONVENTION}
        # A profile that claims history must also admit what is merely this project's habit.
        assert sp.CONVENTION in kinds, profile.id


def test_snes_hardware_limits_are_the_only_hard_ones() -> None:
    assert sp.SNES_CLASSIC.character.hard_colors
    assert sp.SNES_CLASSIC.character.max_colors == 16
    assert not sp.SNES_PREMIUM.character.hard_colors
    assert not sp.HD2D.character.hard_colors
    assert sp.HD2D.lighting == "engine" and "normal" in sp.HD2D.companion_maps


def test_over_the_hardware_palette_is_an_error_not_a_warning() -> None:
    checks = sp.compare(sp.SNES_CLASSIC, "character", _info(16, 24), _metrics(colors=20), None)
    bad = _failed(checks, "color_budget")
    assert bad is not None and bad["level"] == "error"
    assert not sp.verdict(checks)["passed"]


def test_over_a_convention_budget_is_only_a_warning() -> None:
    checks = sp.compare(sp.SNES_PREMIUM, "character", _info(48, 64), _metrics(colors=40), None)
    bad = _failed(checks, "color_budget")
    assert bad is not None and bad["level"] == "warning"
    assert sp.verdict(checks)["passed"]


def test_wrong_canvas_is_flagged_and_right_canvas_is_not() -> None:
    off = sp.compare(sp.SNES_CLASSIC, "character", _info(96, 96), _metrics(), None)
    assert _failed(off, "canvas_size")
    on = sp.compare(sp.SNES_CLASSIC, "character", _info(16, 24), _metrics(), None)
    assert not _failed(on, "canvas_size")


def test_a_tile_may_be_a_multiple_of_the_tile_size() -> None:
    checks = sp.compare(sp.SNES_CLASSIC, "tile", _info(64, 64), _metrics(colors=8, ramps=2), None)
    assert not _failed(checks, "canvas_size")


def test_walk_tag_length_is_judged_per_profile() -> None:
    tag = [{"name": "walk_s", "from": 1, "to": 8}]
    classic = sp.compare(sp.SNES_CLASSIC, "character", _info(16, 24, tag), None, None)
    premium = sp.compare(sp.SNES_PREMIUM, "character", _info(48, 64, tag), None, None)
    assert _failed(classic, "walk_frames:walk_s")
    assert not _failed(premium, "walk_frames:walk_s")


def test_bgr555_accepts_exact_values_and_rejects_the_rest() -> None:
    exact = "#{:02x}{:02x}{:02x}".format(*(((v << 3) | (v >> 2)) for v in (31, 12, 3)))
    assert sp.bgr555_off_grid([exact, "#ffffffff", "#00000000"]) == []
    assert sp.bgr555_off_grid(["#a8664a"]) == ["#a8664a"]


def test_a_transparent_palette_entry_is_not_a_colour() -> None:
    assert sp.bgr555_off_grid(["#123456" + "00"]) == []


def test_the_15_bit_check_is_skipped_for_free_rgb_profiles() -> None:
    checks = sp.compare(sp.HD2D, "character", _info(96, 96), _metrics(10, 6), ["#a8664a"])
    assert not any(c["name"] == "bgr555_palette" for c in checks)


def test_the_15_bit_check_ignores_the_256_entry_default_palette() -> None:
    palette = ["#010203"] * 256
    checks = sp.compare(sp.SNES_PREMIUM, "character", _info(48, 64), _metrics(), palette)
    assert not any(c["name"] == "bgr555_palette" for c in checks)


def test_unknown_profile_and_subject_are_refused_by_name() -> None:
    with pytest.raises(ValidationFailed, match="snes_classic"):
        sp.get_profile("genesis")
    with pytest.raises(ValidationFailed, match="subject"):
        sp.SNES_CLASSIC.budget("dragon")


def test_listing_and_reading_round_trip() -> None:
    listed = {p["id"] for p in sp.list_profiles()}
    assert listed == {"snes_classic", "snes_premium", "hd2d"}
    full = sp.get_profile("hd2d").to_dict()
    assert full["basis"] and full["workflow"]
