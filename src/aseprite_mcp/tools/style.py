"""Style profiles as tools: read a target look as numbers, then judge a sprite against it.

`get_style_profile` is pure (no Aseprite). `validate_sprite_against_style` composes tools
that already exist - `get_sprite_info`, `assess_sprite` and `get_palette` - and compares
their readings with the profile in `core/style_profiles.py`; it measures nothing itself and
saves nothing.
"""

from __future__ import annotations

from ..app import mcp
from ..core import style_profiles
from ..core.manifest import workflow_manifest
from . import inspect, palette


@mcp.tool()
def get_style_profile(profile: str | None = None) -> dict:
    """List the style profiles, or read one in full (pure; no Aseprite).

    Profiles turn a target look into budgets you can plan against before drawing:
    `snes_classic` (16x24-32x48 field sprites, 16 colours, hardware-accurate),
    `snes_premium` (32x48-64x64 hero or boss, 32 colours, 4-7 ramps, 8-frame walk) and
    `hd2d` (flat pixel sprite lit by the engine, 48x64-96x128, normal and emission
    companion maps). Each figure in a profile's `basis` is tagged `hardware`, `reference`
    (read off shipped games by public write-ups) or `convention` (this project's own
    budget): none of them claims to reproduce a studio's internal process.

    Args:
        profile: A profile id. Omit it to list all of them.

    Returns `{ok, profiles}` when listing, `{ok, profile}` for one. Follow its `workflow`
    list to reach the look, then judge the result with `validate_sprite_against_style`.
    """
    if profile is None:
        return {"ok": True, "profiles": style_profiles.list_profiles()}
    return {"ok": True, "profile": style_profiles.get_profile(profile).to_dict()}


@mcp.tool()
def validate_sprite_against_style(
    filename: str,
    profile: str,
    subject: str = "character",
    frame: int = 1,
) -> dict:
    """Judge a finished sprite against a style profile's budgets.

    Compares the sprite's canvas, colour count, ramp count, isolated pixels, animation tag
    lengths and (for the 15-bit profiles) palette values with `profile`. A **hard** limit
    (the 16-colour SNES-classic budget) is an error; a convention is a warning. This counts
    and compares; whether the art is *good* is for `render_preview(views=["color", "value",
    "silhouette"])` to show, and a passing report is not an `ART_APPROVED` verdict.

    Args:
        filename: The sprite, relative to the workspace.
        profile: `snes_classic`, `snes_premium` or `hd2d` (see `get_style_profile`).
        subject: "character" (default), "prop", "icon" or "tile".
        frame: The frame to measure (1-based).

    Returns a ``workflow_manifest.v1`` (kind "validation") whose `validation` block is
    `{passed, checks[], errors[], warnings[]}`; `validation.passed` is the verdict.
    """
    prof = style_profiles.get_profile(profile)
    prof.budget(subject)  # refuses an unknown subject before Aseprite launches
    info = inspect.get_sprite_info(filename)
    measured = inspect.assess_sprite(filename, frame=frame, subject=subject)
    pal = palette.get_palette(filename)
    checks = style_profiles.compare(
        prof, subject, info, measured.get("metrics"), pal.get("colors"))
    report = style_profiles.verdict(checks)
    actions = [f"Fix: {e}" for e in report["errors"]]
    actions += [f"Consider: {w}" for w in report["warnings"]]
    if not actions:
        actions = ["Within budget. Look at it: render_preview(views=['color','value','silhouette'])."]
    return workflow_manifest(
        "validation",
        validation=report,
        warnings=report["warnings"],
        suggested_next_actions=actions,
    )
