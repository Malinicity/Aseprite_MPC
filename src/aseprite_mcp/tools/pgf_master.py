"""PGF Master Lab procedural generation tools integrated with Aseprite Lua."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Iterable
from pathlib import Path
from typing import Any

from art_library.expanded_art import (
    build_biome_environment,
    build_monster,
    build_npc,
)
from pgf.domain.assets import AssetSpec, Family, Motion, View
from pgf.domain.world import WorldSpec, route

from ..app import mcp
from ..core import config
from ..core.errors import ValidationFailed, WorkspaceError
from ..core.paths import discard_selection_sidecar
from ..core.pgf_bridge import (
    assess_asset_report,
    build_aseprite_from_frames,
    build_aseprite_from_world,
    build_framework,
    compose_world_scene,
    export_frame_png,
    export_sfx_wav,
    export_surface_png,
    illuminate_asset,
    parse_design,
)
from ..core.runner import run_lua
from .common import lua_path, resolve_path


def _resolve_prefix(output_prefix: str) -> Path:
    """The path outputs are named after, without an extension this module adds itself.

    Only a known extension is dropped. `Path.with_suffix` would read the `.v2` of
    `hero.v2` as one, and write `hero.png` over a different asset.
    """
    base = resolve_path(output_prefix)
    if base.suffix.lower() in (".png", ".aseprite", ".ase"):
        base = base.with_suffix("")
    return base


def _named(base: Path, suffix: str) -> Path:
    return base.with_name(base.name + suffix)


def _refuse_clobber(paths: Iterable[Path], overwrite: bool) -> None:
    """Check every output of a call before the first of them is written.

    One check for the whole set, so a refusal over the last file cannot leave the
    earlier ones behind, which would then refuse the caller's own retry.
    """
    if overwrite:
        return
    for path in paths:
        if path.exists():
            raise WorkspaceError(
                f"Output '{path}' already exists. Pass overwrite=True to replace it."
            )


def _materialize(
    frames: list[Any],
    ase_path: Path,
    *,
    tags: list[tuple[str, int, int]] | None = None,
    duration_ms: int = 100,
    overwrite: bool = False,
) -> dict[str, Any]:
    lua_body, args = build_aseprite_from_frames(
        frames, lua_path(ase_path), tags=tags, duration_ms=duration_ms, overwrite=overwrite
    )
    result = run_lua(lua_body, args)
    # A replaced sprite must not inherit the selection of the one it replaced.
    discard_selection_sidecar(ase_path)
    return result


@mcp.tool()
def pgf_generate_asset(
    output_prefix: str,
    family: str = "character",
    seed: int = 0,
    view: str = "right",
    role: str = "scout",
    hair_style: str = "swept",
    expression: str = "neutral",
    skin: str = "#d39770",
    hair: str = "#65403f",
    cloth: str = "#3e7775",
    trousers: str = "#494558",
    leather: str = "#86573d",
    accent: str = "#d4a265",
    materialize_aseprite: bool = True,
    overwrite: bool = False,
) -> dict[str, Any]:
    """Generate a semantic 96x96 PGF asset base (PNG + optional layered .aseprite).

    Families: character, creature, prop, flora, architecture, terrain, environment, effect.
    """
    base = _resolve_prefix(output_prefix)
    png_path = _named(base, ".png")
    ase_path = _named(base, ".aseprite")

    design = parse_design(
        role=role,
        hair_style=hair_style,
        expression=expression,
        skin=skin,
        hair=hair,
        cloth=cloth,
        trousers=trousers,
        leather=leather,
        accent=accent,
    )
    spec = AssetSpec(
        family=Family(family.lower()),
        seed=int(seed),
        design=design,
        view=View(view.lower()),
    )
    _refuse_clobber([png_path, *([ase_path] if materialize_aseprite else [])], overwrite)

    fw = build_framework(_named(base, ".pgf"))
    asset = fw.asset(spec)
    qa = assess_asset_report(asset)
    export_frame_png(asset.frame, png_path)

    result: dict[str, Any] = {
        "status": "SEMANTIC_BASE_READY" if qa["technical_pass"] else "TECHNICAL_FAIL",
        "png_file": str(png_path),
        "qa": qa,
    }
    if materialize_aseprite:
        result["aseprite"] = _materialize([asset.frame], ase_path, overwrite=overwrite)
    return result


@mcp.tool()
def pgf_generate_character_views(
    output_prefix: str,
    seed: int = 0,
    role: str = "scout",
    hair_style: str = "swept",
    expression: str = "neutral",
    skin: str = "#d39770",
    hair: str = "#65403f",
    cloth: str = "#3e7775",
    trousers: str = "#494558",
    leather: str = "#86573d",
    accent: str = "#d4a265",
    materialize_aseprite: bool = True,
    overwrite: bool = False,
) -> dict[str, Any]:
    """Generate all 4 directional views (right, left, front, back) for a character/NPC."""
    base = _resolve_prefix(output_prefix)
    ase_path = _named(base, ".aseprite")
    design = parse_design(
        role=role,
        hair_style=hair_style,
        expression=expression,
        skin=skin,
        hair=hair,
        cloth=cloth,
        trousers=trousers,
        leather=leather,
        accent=accent,
    )
    spec = AssetSpec(family=Family.CHARACTER, seed=int(seed), design=design, view=View.RIGHT)
    fw = build_framework(_named(base, ".pgf"))
    views = fw.views(spec)

    pngs = [_named(base, f"_{v.spec.view.value}.png") for v in views]
    _refuse_clobber([*pngs, *([ase_path] if materialize_aseprite else [])], overwrite)

    view_reports: list[dict[str, Any]] = []
    for v_asset, v_png in zip(views, pngs, strict=True):
        export_frame_png(v_asset.frame, v_png)
        rep = assess_asset_report(v_asset)
        rep["png_file"] = str(v_png)
        view_reports.append(rep)

    all_ok = all(r["technical_pass"] for r in view_reports)
    result: dict[str, Any] = {
        "status": "SEMANTIC_BASE_READY" if all_ok else "TECHNICAL_FAIL",
        "views": view_reports,
    }
    if materialize_aseprite:
        tags = [(v.spec.view.value, i + 1, i + 1) for i, v in enumerate(views)]
        result["aseprite"] = _materialize(
            [v.frame for v in views], ase_path, tags=tags, overwrite=overwrite
        )
    return result


@mcp.tool()
def pgf_generate_clip(
    output_prefix: str,
    family: str = "character",
    motion: str = "walk",
    seed: int = 0,
    view: str = "right",
    role: str = "scout",
    ticks_per_frame: int = 6,
    hair_style: str = "swept",
    expression: str = "neutral",
    skin: str = "#d39770",
    hair: str = "#65403f",
    cloth: str = "#3e7775",
    trousers: str = "#494558",
    leather: str = "#86573d",
    accent: str = "#d4a265",
    materialize_aseprite: bool = True,
    overwrite: bool = False,
) -> dict[str, Any]:
    """Generate an animated PGF motion clip (idle, walk, pulse) with tags and layered .aseprite.

    The look parameters (`role`, `hair_style`, `expression` and the six colours) are the same
    as `pgf_generate_character_views` and **default to the same values**: pass the ones you
    gave the views, or the clip comes out in the default scout palette and does not match
    them. A walk is 8 distinct poses (contact, down, passing, up on each leg) and an idle
    is 8 poses with a blink; `ticks_per_frame` sets the pace (6 ticks is 100 ms).
    """
    base = _resolve_prefix(output_prefix)
    ase_path = _named(base, ".aseprite")
    spec = AssetSpec(
        family=Family(family.lower()),
        seed=int(seed),
        design=parse_design(
            role=role,
            hair_style=hair_style,
            expression=expression,
            skin=skin,
            hair=hair,
            cloth=cloth,
            trousers=trousers,
            leather=leather,
            accent=accent,
        ),
        view=View(view.lower()),
    )
    fw = build_framework(_named(base, ".pgf"))
    clip = fw.clip(spec, Motion(motion.lower()), ticks_per_frame=int(ticks_per_frame))

    pngs = [
        _named(base, f"_{clip.motion.value}_{idx:02d}.png")
        for idx in range(1, len(clip.frames) + 1)
    ]
    _refuse_clobber([*pngs, *([ase_path] if materialize_aseprite else [])], overwrite)

    frame_reports: list[dict[str, Any]] = []
    for f_asset, f_png in zip(clip.frames, pngs, strict=True):
        export_frame_png(f_asset.frame, f_png)
        rep = assess_asset_report(f_asset)
        rep["png_file"] = str(f_png)
        frame_reports.append(rep)

    all_ok = all(r["technical_pass"] for r in frame_reports)
    result: dict[str, Any] = {
        "status": "SEMANTIC_BASE_READY" if all_ok else "TECHNICAL_FAIL",
        "motion": clip.motion.value,
        "frame_count": len(clip.frames),
        "ticks_per_frame": clip.ticks_per_frame,
        "frames": frame_reports,
    }
    if materialize_aseprite:
        result["aseprite"] = _materialize(
            [a.frame for a in clip.frames],
            ase_path,
            tags=[(clip.motion.value, 1, len(clip.frames))],
            duration_ms=max(20, int(clip.ticks_per_frame * 1000 / 60)),
            overwrite=overwrite,
        )
    return result


def _world_outputs(
    out: Path, width_tiles: int, height_tiles: int, materialize_aseprite: bool
) -> list[Path]:
    paths = [out / "world.pgf", out / "world_terrain.png"]
    # Matches `compose_world_scene`, which places actors only once one 96 px asset fits.
    if width_tiles * 16 >= 96 and height_tiles * 16 >= 96:
        paths.append(out / "world_actors.png")
    if materialize_aseprite:
        paths.append(out / "world.aseprite")
    return paths


@mcp.tool()
def pgf_generate_world(
    output_dir: str,
    width_tiles: int = 12,
    height_tiles: int = 12,
    seed: int = 73,
    route_start_x: int | None = None,
    route_start_y: int | None = None,
    route_goal_x: int | None = None,
    route_goal_y: int | None = None,
    materialize_aseprite: bool = True,
    overwrite: bool = False,
) -> dict[str, Any]:
    """Generate a deterministic PGF world with seamless 16x16 autotiling, collision mask, and route.

    Pass all four route_* coordinates (in tiles) to compute a route, or none of them. An
    empty `route_cells` with all four given means no walkable path exists.
    """
    out = resolve_path(output_dir)
    spec = WorldSpec(int(width_tiles), int(height_tiles), int(seed))
    ends = (route_start_x, route_start_y, route_goal_x, route_goal_y)
    given = [v is not None for v in ends]
    if any(given) and not all(given):
        raise ValidationFailed(
            "A route needs all four of route_start_x, route_start_y, route_goal_x and "
            "route_goal_y, or none of them."
        )
    if all(given) and not (
        0 <= ends[0] < spec.width and 0 <= ends[2] < spec.width
        and 0 <= ends[1] < spec.height and 0 <= ends[3] < spec.height
    ):
        raise ValidationFailed(
            f"route coordinates are in tiles and must lie inside the {spec.width}x{spec.height} world."
        )
    _refuse_clobber(
        _world_outputs(out, spec.width, spec.height, materialize_aseprite), overwrite
    )
    out.mkdir(parents=True, exist_ok=True)

    fw = build_framework(out / "world.pgf")
    snap = fw.world(spec)
    fw.save(snap)
    surface = fw.map(snap)

    path_cells: tuple[tuple[int, int], ...] = ()
    if all(given):
        path_cells = route(snap.world, (ends[0], ends[1]), (ends[2], ends[3]))

    export_surface_png(surface, out / "world_terrain.png")
    scene_info = compose_world_scene(spec.width, spec.height, spec.seed, out)

    result: dict[str, Any] = {
        "status": "WORLD_COMPILED",
        "world_digest": snap.world.digest,
        "surface_digest": surface.digest,
        "width_tiles": spec.width,
        "height_tiles": spec.height,
        "route_cells": [list(c) for c in path_cells],
        "scene": scene_info,
    }
    if materialize_aseprite:
        ase_path = out / "world.aseprite"
        lua_body, args = build_aseprite_from_world(
            snap.world,
            surface,
            lua_path(ase_path),
            path_cells=path_cells,
            overwrite=overwrite,
        )
        result["aseprite"] = run_lua(lua_body, args)
        discard_selection_sidecar(ase_path)
    return result


@mcp.tool()
def pgf_illuminate_asset(
    output_prefix: str,
    family: str = "prop",
    seed: int = 73,
    light_x: int = 48,
    light_y: int = 40,
    radius: int = 36,
    strength: int = 2,
    materialize_aseprite: bool = True,
    overwrite: bool = False,
) -> dict[str, Any]:
    """Apply PGF discrete palette-index illumination to an asset without alpha blur."""
    base = _resolve_prefix(output_prefix)
    png_path = _named(base, ".png")
    ase_path = _named(base, ".aseprite")
    spec = AssetSpec(family=Family(family.lower()), seed=int(seed))
    _refuse_clobber([png_path, *([ase_path] if materialize_aseprite else [])], overwrite)

    fw = build_framework(_named(base, ".pgf"))
    lit = illuminate_asset(fw.asset(spec), (int(light_x), int(light_y)), int(radius), int(strength))
    qa = assess_asset_report(lit)
    export_frame_png(lit.frame, png_path)

    result: dict[str, Any] = {
        "status": "SEMANTIC_BASE_READY" if qa["technical_pass"] else "TECHNICAL_FAIL",
        "png_file": str(png_path),
        "qa": qa,
    }
    if materialize_aseprite:
        result["aseprite"] = _materialize([lit.frame], ase_path, overwrite=overwrite)
    return result


@mcp.tool()
def pgf_synthesize_sfx(
    filename: str,
    kind: str = "step",
    seed: int = 0,
    duration_ms: int = 240,
    rate: int = 22050,
    overwrite: bool = False,
) -> dict[str, Any]:
    """Synthesize a deterministic procedural 16-bit PCM WAV sound effect (step, spark, chime)."""
    out = resolve_path(filename)
    if not overwrite and out.exists():
        raise WorkspaceError(f"Output '{out}' already exists. Pass overwrite=True to replace it.")
    return export_sfx_wav(
        kind=kind, seed=int(seed), duration_ms=int(duration_ms), rate=int(rate), out_path=out
    )


@mcp.tool()
def pgf_generate_monster(
    output_prefix: str,
    archetype: str = "slime",
    seed: int = 0,
    view: str = "right",
    motion: str | None = None,
    ticks_per_frame: int = 6,
    materialize_aseprite: bool = True,
    overwrite: bool = False,
) -> dict[str, Any]:
    """Generate a semantic monster sprite or 8-frame clip (beast, slime, golem, wraith)."""
    base = _resolve_prefix(output_prefix)
    ase_path = _named(base, ".aseprite")

    assets = [
        build_monster(archetype=archetype, seed=int(seed), view=view, motion=motion, phase=phase)
        for phase in range(1 if motion is None else 8)
    ]
    if motion is None:
        pngs = [_named(base, ".png")]
        tags = None
    else:
        tag = Motion(motion.lower()).value
        pngs = [_named(base, f"_{tag}_{idx:02d}.png") for idx in range(1, 9)]
        tags = [(tag, 1, 8)]
    _refuse_clobber([*pngs, *([ase_path] if materialize_aseprite else [])], overwrite)

    reports: list[dict[str, Any]] = []
    for asset, png_path in zip(assets, pngs, strict=True):
        export_frame_png(asset.frame, png_path)
        rep = assess_asset_report(asset)
        rep["png_file"] = str(png_path)
        reports.append(rep)

    all_ok = all(r["technical_pass"] for r in reports)
    result: dict[str, Any] = {
        "status": "SEMANTIC_BASE_READY" if all_ok else "TECHNICAL_FAIL",
        "archetype": archetype.lower(),
        "frames": reports,
    }
    if materialize_aseprite:
        result["aseprite"] = _materialize(
            [a.frame for a in assets],
            ase_path,
            tags=tags,
            duration_ms=max(20, int(ticks_per_frame * 1000 / 60)),
            overwrite=overwrite,
        )
    return result


@mcp.tool()
def pgf_generate_npc(
    output_prefix: str,
    archetype: str = "villager",
    seed: int = 0,
    view: str = "right",
    expression: str = "neutral",
    materialize_aseprite: bool = True,
    overwrite: bool = False,
) -> dict[str, Any]:
    """Generate a role-styled NPC base (villager, guard, mage, merchant) with semantic layers."""
    base = _resolve_prefix(output_prefix)
    png_path = _named(base, ".png")
    ase_path = _named(base, ".aseprite")

    asset = build_npc(archetype=archetype, seed=int(seed), view=view, expression=expression)
    _refuse_clobber([png_path, *([ase_path] if materialize_aseprite else [])], overwrite)

    qa = assess_asset_report(asset)
    export_frame_png(asset.frame, png_path)

    result: dict[str, Any] = {
        "status": "SEMANTIC_BASE_READY" if qa["technical_pass"] else "TECHNICAL_FAIL",
        "archetype": archetype.lower(),
        "png_file": str(png_path),
        "qa": qa,
    }
    if materialize_aseprite:
        result["aseprite"] = _materialize([asset.frame], ase_path, overwrite=overwrite)
    return result


@mcp.tool()
def pgf_generate_biome_pack(
    output_dir: str,
    biome: str = "meadow",
    seed: int = 73,
    width_tiles: int = 12,
    height_tiles: int = 12,
    npc_archetype: str = "villager",
    monster_archetype: str = "slime",
    materialize_aseprite: bool = True,
    overwrite: bool = False,
) -> dict[str, Any]:
    """Generate a complete biome pack (world, environment, NPC, monster, manifest + MasterSkill QA).

    The manifest names `world.aseprite` as its native source, so it is only written and
    validated when materialize_aseprite is true; otherwise `manifest_path` is null.
    """
    from .master_skill import master_skill_validate_manifest

    out = resolve_path(output_dir)
    ws = config.resolved_workspace()
    if materialize_aseprite and not out.is_relative_to(ws):
        raise ValidationFailed(
            f"output_dir must be inside the workspace ({ws}): the manifest validator only "
            "reads there. Use a relative path, or pass materialize_aseprite=False."
        )

    # Every argument is checked, and every output, before the first file is written.
    spec = WorldSpec(int(width_tiles), int(height_tiles), int(seed))
    env_asset = build_biome_environment(biome=biome, seed=spec.seed)
    build_npc(archetype=npc_archetype)
    build_monster(archetype=monster_archetype)

    env_png = out / f"env_{biome.lower()}.png"
    npc_prefix = out / f"npc_{npc_archetype.lower()}"
    monster_prefix = out / f"monster_{monster_archetype.lower()}"
    manifest_path = out / "asset_manifest.json"
    _refuse_clobber(
        [
            *_world_outputs(out, spec.width, spec.height, materialize_aseprite),
            env_png,
            _named(npc_prefix, ".png"),
            _named(monster_prefix, ".png"),
            *([manifest_path] if materialize_aseprite else []),
        ],
        overwrite,
    )

    mid = spec.width // 2
    world_res = pgf_generate_world(
        output_dir=output_dir,
        width_tiles=spec.width,
        height_tiles=spec.height,
        seed=spec.seed,
        route_start_x=mid,
        route_start_y=0,
        route_goal_x=mid,
        route_goal_y=spec.height - 1,
        materialize_aseprite=materialize_aseprite,
        overwrite=overwrite,
    )
    export_frame_png(env_asset.frame, env_png)
    npc_res = pgf_generate_npc(
        output_prefix=f"{output_dir}/{npc_prefix.name}",
        archetype=npc_archetype,
        seed=spec.seed + 1,
        materialize_aseprite=False,
        overwrite=overwrite,
    )
    mon_res = pgf_generate_monster(
        output_prefix=f"{output_dir}/{monster_prefix.name}",
        archetype=monster_archetype,
        seed=spec.seed + 2,
        materialize_aseprite=False,
        overwrite=overwrite,
    )

    assets_ok = all(
        r["status"] == "SEMANTIC_BASE_READY" for r in (npc_res, mon_res)
    )
    result: dict[str, Any] = {
        "status": "SEMANTIC_BASE_READY" if assets_ok else "TECHNICAL_FAIL",
        "biome": biome.lower(),
        "world": world_res,
        "environment_png": str(env_png),
        "npc": npc_res,
        "monster": mon_res,
        "manifest_path": None,
        "manifest_validation": None,
    }
    if not materialize_aseprite:
        return result

    def _rel(p: Path | str) -> str:
        return Path(p).resolve().relative_to(ws).as_posix()

    def _sha(p: Path | str) -> str:
        return hashlib.sha256(Path(p).read_bytes()).hexdigest()

    asset_files = [
        ("env", env_png, "environment"),
        ("npc", npc_res["png_file"], "character"),
        ("monster", mon_res["frames"][0]["png_file"], "creature"),
    ]
    native = out / "world.aseprite"
    # v1: the v2 contract requires at least one engine target (Godot or Unity), and a
    # freshly generated pack has not been imported into either.
    manifest = {
        "schema_version": "aseprite_master.asset_manifest.v1",
        "asset_id": f"{biome.lower()}_pack_{spec.seed}",
        "asset_kind": "environment",
        "profile": "snes_hd",
        "source_aseprite": _rel(native),
        "source_sha256": _sha(native),
        "files": [
            {
                "id": aid,
                "kind": "png",
                "path": _rel(fpath),
                "sha256": _sha(fpath),
                "width": 96,
                "height": 96,
                "max_colors": 32,
                "category": cat,
            }
            for aid, fpath, cat in asset_files
        ],
    }
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    validation = master_skill_validate_manifest(_rel(manifest_path))

    result["manifest_path"] = str(manifest_path)
    result["manifest_validation"] = validation
    result["status"] = (
        "BIOME_PACK_READY" if assets_ok and validation["technical_pass"] else "TECHNICAL_FAIL"
    )
    return result
