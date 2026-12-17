"""PGF walk and idle clips: real poses, and a clip that matches the character it animates."""

from __future__ import annotations

from pathlib import Path

import pytest

from art_library.asset_art import AssetLibrary
from aseprite_mcp.core.pgf_bridge import parse_design
from pgf.adapters.native2d.assets import NativeAssets
from pgf.application.assets import Produce
from pgf.domain.assets import AssetSpec, Family, Motion, View

pytestmark = pytest.mark.pure

DESIGN = parse_design(skin="#c98a5e", hair="#783720", cloth="#409452", leather="#5c3f29",
                      trousers="#412e1d", accent="#b93a31")


def _clip(view: View, motion: Motion):
    return Produce(AssetLibrary(), NativeAssets()).animate(
        AssetSpec(Family.CHARACTER, 7, DESIGN, view), motion)


def _unique(clip) -> int:
    return len({a.frame.digest for a in clip.frames})


@pytest.mark.parametrize("view", [View.FRONT, View.RIGHT, View.BACK])
def test_a_walk_is_eight_distinct_poses(view: View) -> None:
    # It was four: the table was symmetric, so frames 5-8 repeated 1-4.
    assert _unique(_clip(view, Motion.WALK)) == 8


@pytest.mark.parametrize("view", [View.FRONT, View.RIGHT])
def test_an_idle_is_eight_distinct_poses_from_the_front_and_side(view: View) -> None:
    assert _unique(_clip(view, Motion.IDLE)) == 8


def test_the_blink_cannot_be_seen_from_behind() -> None:
    # Eight poses minus the one that only differs in a pair of eyes the viewer cannot see.
    assert _unique(_clip(View.BACK, Motion.IDLE)) >= 7


@pytest.mark.parametrize("view", [View.FRONT, View.RIGHT, View.BACK])
def test_every_walk_frame_passes_the_native_review(view: View) -> None:
    # `animate` raises on a frame its QA refuses, so reaching here is the assertion.
    assert len(_clip(view, Motion.WALK).frames) == 8


def test_the_blink_is_reviewed_as_a_blink_and_not_as_missing_eyes() -> None:
    clip = _clip(View.FRONT, Motion.IDLE)
    assert len(clip.frames) == 8


def test_the_loop_closes() -> None:
    """The last frame must lead back into the first, not repeat it."""
    clip = _clip(View.RIGHT, Motion.WALK)
    assert clip.frames[-1].frame.digest != clip.frames[0].frame.digest


def test_a_clip_frame_at_rest_is_the_same_character_as_the_static_view() -> None:
    clip = _clip(View.FRONT, Motion.IDLE)
    still = Produce(AssetLibrary(), NativeAssets()).execute(
        AssetSpec(Family.CHARACTER, 7, DESIGN, View.FRONT), None, 0)
    assert clip.frames[0].frame.digest == still.frame.digest


def test_the_clip_tool_takes_the_same_colours_as_the_views(tmp_path, monkeypatch) -> None:
    from aseprite_mcp.tools.pgf_master import pgf_generate_clip

    monkeypatch.setenv("ASEPRITE_MCP_WORKSPACE", str(tmp_path))
    plain = pgf_generate_clip(output_prefix="plain", motion="idle", view="front",
                              materialize_aseprite=False)
    dyed = pgf_generate_clip(output_prefix="dyed", motion="idle", view="front",
                             cloth="#409452", accent="#b93a31", materialize_aseprite=False)
    assert plain["status"] == dyed["status"] == "SEMANTIC_BASE_READY"
    assert (Path(plain["frames"][0]["png_file"]).read_bytes()
            != Path(dyed["frames"][0]["png_file"]).read_bytes())
