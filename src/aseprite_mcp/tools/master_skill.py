"""Aseprite_MasterSkill v4.0 integration: guidance, templates, and static manifest QA."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any

from ..app import mcp
from ..core import config
from ..core.errors import ValidationFailed, WorkspaceError
from ..core.skill_data import skill_root
from .common import resolve_path


def _safe_skill_file(rel_path: str) -> Path:
    if not rel_path or rel_path.startswith(("/", "\\")) or ":" in rel_path or "\x00" in rel_path:
        raise ValidationFailed(f"Invalid skill relative path: {rel_path!r}")
    root = skill_root().resolve()
    target = (root / rel_path).resolve()
    if not target.is_relative_to(root):
        raise ValidationFailed(f"Path escapes master_skill root: {rel_path!r}")
    if not target.is_file():
        raise ValidationFailed(f"MasterSkill document not found: {rel_path}")
    return target


@mcp.tool()
def master_skill_get_guidance(doc: str = "SKILL.md") -> dict[str, Any]:
    """Read Aseprite_MasterSkill v4.0 guidance, references, or templates.

    Examples: 'SKILL.md', 'references/production-workflow.md', 'references/snes-hd-style.md',
    'references/eastward-cinematic-style.md', 'references/godot-export.md',
    'references/unity-6-export.md', 'templates/art-brief.json'.
    """
    path = _safe_skill_file(doc)
    return {
        "doc": doc,
        "content": path.read_text(encoding="utf-8"),
    }


@mcp.tool()
def master_skill_validate_manifest(manifest_path: str) -> dict[str, Any]:
    """Run MasterSkill's static technical validator on an asset manifest JSON inside the workspace."""
    manifest = resolve_path(manifest_path)
    if not manifest.is_file():
        raise WorkspaceError(f"Manifest not found: {manifest}")

    validator = skill_root() / "scripts" / "validate_assets.py"
    if not validator.is_file():
        raise WorkspaceError(f"Validator script missing: {validator}")

    ws = config.resolved_workspace()
    import tempfile

    with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as tf:
        report_path = Path(tf.name)
    try:
        proc = subprocess.run(
            [
                sys.executable,
                str(validator),
                "--root",
                str(ws),
                "--manifest",
                str(manifest),
                "--report",
                str(report_path),
            ],
            capture_output=True,
            # Under the stdio transport the server's stdin is the client's JSON-RPC
            # stream; a child must not inherit it.
            stdin=subprocess.DEVNULL,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=30,
            check=False,
        )
        raw_report = report_path.read_text(encoding="utf-8").strip() if report_path.is_file() else ""
    finally:
        report_path.unlink(missing_ok=True)

    stdout = proc.stdout.strip()
    try:
        parsed = json.loads(raw_report) if raw_report else (json.loads(stdout) if stdout else {})
    except json.JSONDecodeError:
        parsed = {"raw_stdout": stdout, "raw_report": raw_report}

    return {
        "exit_code": proc.returncode,
        "technical_pass": proc.returncode == 0,
        "stderr": proc.stderr.strip() or None,
        "report": parsed,
    }


@mcp.resource("skill://aseprite-master/SKILL.md")
def resource_skill_index() -> str:
    """MasterSkill v4.0 root router instructions."""
    return _safe_skill_file("SKILL.md").read_text(encoding="utf-8")


@mcp.resource("skill://aseprite-master/references/{name}")
def resource_skill_reference(name: str) -> str:
    """Read a MasterSkill reference document (e.g., production-workflow.md, snes-hd-style.md)."""
    return _safe_skill_file(f"references/{name}").read_text(encoding="utf-8")


@mcp.resource("skill://aseprite-master/templates/{name}")
def resource_skill_template(name: str) -> str:
    """Read a MasterSkill JSON template (e.g., art-brief.json, style-bible.json)."""
    return _safe_skill_file(f"templates/{name}").read_text(encoding="utf-8")


@mcp.prompt()
def p0_p8_production_workflow(asset_goal: str, target_engine: str = "godot") -> str:
    """Execute the MasterSkill P0-P8 pipeline combined with PGF semantic bases and Aseprite."""
    return (
        f"Produce original pixel art for: {asset_goal} (target engine: {target_engine}).\n"
        "1. Read `master_skill_get_guidance('SKILL.md')` and `references/production-workflow.md`.\n"
        "2. Pick the look first: `get_style_profile()` lists `snes_classic`, `snes_premium` and "
        "`hd2d`; read the one you want in full and keep to its canvas, colour and frame budgets "
        "(`references/style-profiles.md`).\n"
        "3. Build a deterministic semantic base with `pgf_generate_character_views`, then "
        "`pgf_generate_clip` per view and motion **with the same design and seed** (the clip takes "
        "the same colour and style parameters as the views), or `pgf_generate_asset`, "
        "`pgf_generate_npc`, `pgf_generate_monster`, `pgf_generate_world`. PGF is 96x96 and "
        "realistic in proportion: a 16x24 chibi is drawn by hand with `draw_pixel_map` "
        "(`references/pgf-workflow.md`).\n"
        "4. Refine silhouette, material clusters, shading (`shade_region_by_light`, `dither_band`, "
        "`outline_smart`), and animations in Aseprite.\n"
        "5. Inspect at 1x via `render_preview(views=['color', 'value', 'silhouette'])` and, for "
        "motion, `render_preview(frames=[1..8])` and `validate_loop`.\n"
        "6. Validate with `assess_sprite`, `validate_sprite_against_style`, "
        "`validate_sprite_for_game_export`, and `master_skill_validate_manifest` before "
        "exporting to Godot/Unity. A passing report is `TECHNICAL_PASS`, not `ART_APPROVED`."
    )


@mcp.prompt()
def world_and_biome_workflow(biome: str = "meadow", seed: int = 73) -> str:
    """Generate a cohesive world, 16x16 autotiled terrain, NPC, and monster biome pack."""
    return (
        f"Build a cohesive {biome} biome pack (seed={seed}).\n"
        "1. Call `pgf_generate_biome_pack` to compile terrain, environment, NPC, monster, and manifest.\n"
        "2. Materialize key assets into `.aseprite` for manual/agent refinement and 1x visual QA.\n"
        "3. Read `references/tiles-biomes.md` and `references/portfolio-consistency.md` to verify "
        "value contrast and tile repetition."
    )
