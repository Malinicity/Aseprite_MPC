#!/usr/bin/env python3
"""Read-only technical validator for Godot/Unity Aseprite art manifests (v1/v2).

Does not run Aseprite or Godot, assess aesthetic beauty, or edit project assets.
License: MIT (original work).
"""
from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path
from typing import Any

try:
    from PIL import Image
except ImportError as exc:
    raise SystemExit("Install Pillow: python -m pip install 'Pillow>=10'") from exc


PNG_TYPES = {"png", "spritesheet_png", "frame_png", "tile_png", "mask_png"}


def safe_file(root: Path, raw: str) -> Path:
    if not isinstance(raw, str) or not raw.strip():
        raise ValueError("Empty/non-string asset path")
    if Path(raw).is_absolute() or raw.startswith(("\\", "/")) or ":" in raw or "\x00" in raw:
        raise ValueError(f"Non-relative asset path: {raw!r}")
    resolved_root = root.resolve()
    p = (resolved_root / raw).resolve()
    if not p.is_relative_to(resolved_root):
        raise ValueError(f"Asset escapes root: {raw!r}")
    return p


def checksum(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def normalized_hex(value: str) -> str:
    val = value.strip().lstrip("#").upper()
    if len(val) not in (6, 8) or any(c not in "0123456789ABCDEF" for c in val):
        raise ValueError(f"Invalid HEX color {value!r}")
    return "#" + val[:6]


def png_stats(path: Path, *, allowed_palette: set[str] | None = None) -> dict[str, Any]:
    with Image.open(path) as source:
        if source.width * source.height > 8_388_608:
            raise ValueError("Image exceeds validator 8M pixel safety budget")
        if source.format != "PNG":
            raise ValueError(f"Expected PNG, got {source.format}")
        img = source.convert("RGBA")
        pixels = list(img.get_flattened_data() if hasattr(img, "get_flattened_data") else img.getdata())
        opaque = [p for p in pixels if p[3] > 0]
        colors = Counter(f"#{r:02X}{g:02X}{b:02X}" for r, g, b, a in opaque)
        missing = sorted(set(colors) - allowed_palette) if allowed_palette is not None else []
        bbox = img.getchannel("A").getbbox()
        return {"width": img.width, "height": img.height, "opaque_pixels": len(opaque),
                "transparent_pixels": len(pixels) - len(opaque), "partial_alpha_pixels": sum(0 < p[3] < 255 for p in pixels),
                "unique_colors": len(colors), "colors_top": colors.most_common(8),
                "bounding_box": list(bbox) if bbox else None,
                "off_palette_colors": missing[:30]}


def inspect_sheet_metadata(metadata: dict, sheet_size: tuple[int, int]) -> list[str]:
    errors: list[str] = []
    frames = metadata.get("frames")
    if isinstance(frames, dict):
        frame_data = list(frames.values())
    elif isinstance(frames, list):
        frame_data = frames
    else:
        return ["spritesheet metadata: frames must be JSON array or object"]
    if not frame_data:
        errors.append("spritesheet metadata: no frames")
    for idx, entry in enumerate(frame_data):
        rect = entry.get("frame") if isinstance(entry, dict) else None
        if not isinstance(rect, dict):
            errors.append(f"metadata frame[{idx}] missing rectangle")
            continue
        try:
            x, y, w, h = (int(rect[k]) for k in ("x", "y", "w", "h"))
        except (ValueError, TypeError, KeyError):
            errors.append(f"metadata frame[{idx}] malformed coordinates")
            continue
        if w <= 0 or h <= 0 or x < 0 or y < 0 or x + w > sheet_size[0] or y + h > sheet_size[1]:
            errors.append(f"metadata frame[{idx}] outside sheet {sheet_size}")
        if "duration" in entry and (not isinstance(entry["duration"], (int, float)) or entry["duration"] <= 0):
            errors.append(f"metadata frame[{idx}] invalid duration")
    tags = (metadata.get("meta") or {}).get("frameTags") or []
    for tag in tags:
        try:
            a, b = int(tag["from"]), int(tag["to"])
            if a < 0 or b < a or b >= len(frame_data):
                errors.append(f"tag {tag.get('name')} range invalid: {a}..{b}")
        except (TypeError, ValueError, KeyError):
            errors.append("tag with invalid range")
    return errors


def validate(manifest: dict[str, Any], root: Path) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []
    evidence: list[dict[str, Any]] = []
    if manifest.get("schema_version") != "aseprite_master.asset_manifest.v1":
        errors.append("Unsupported/missing schema_version")
    if not manifest.get("asset_id"):
        errors.append("Missing asset_id")
    if manifest.get("profile") not in {"snes_hd", "cinematic_pixel", "classic_snes_hw"}:
        errors.append("Unknown/missing style profile")
    sources = [manifest.get("source_aseprite", "")]
    files = manifest.get("files", [])
    if not isinstance(files, list) or not files:
        errors.append("No exported files listed; placeholder manifests cannot pass")
        files = []
    allowed = None
    policy = manifest.get("palette", {})
    if policy.get("enforce"):
        try:
            allowed = {normalized_hex(x) for x in policy.get("allowed_hex", [])}
            if not allowed:
                errors.append("Palette enforcement enabled with empty palette")
        except (TypeError, ValueError) as exc:
            errors.append(str(exc))
    source = sources[0]
    try:
        path = safe_file(root, source)
        if path.suffix.lower() not in {".aseprite", ".ase"}:
            errors.append("Native source must be .aseprite or .ase")
        if not path.is_file() or path.stat().st_size < 128:
            errors.append(f"Missing/empty/truncated native source: {source}")
        else:
            with path.open("rb") as f:
                header = f.read(14)
            if header[4:6] != bytes.fromhex("E0A5"):
                errors.append(f"{source}: missing Aseprite binary magic A5E0")
            else:
                evidence.append({"kind": "aseprite_source", "path": source, "sha256": checksum(path)})
    except (ValueError, OSError) as exc:
        errors.append(str(exc))

    image_info = {}
    for spec in files:
        if not isinstance(spec, dict):
            errors.append("Malformed files entry")
            continue
        raw, kind = spec.get("path", ""), spec.get("kind", "")
        try:
            path = safe_file(root, raw)
            if not path.is_file() or path.stat().st_size == 0:
                errors.append(f"Missing/empty output: {raw}")
                continue
            item = {"kind": kind, "path": raw, "sha256": checksum(path), "bytes": path.stat().st_size}
            if kind in PNG_TYPES:
                stats = png_stats(path, allowed_palette=allowed)
                item.update(stats)
                image_info[raw] = stats
                for dim in ("width", "height"):
                    if dim in spec and spec[dim] != stats[dim]:
                        errors.append(f"{raw}: expected {dim}={spec[dim]}, got {stats[dim]}")
                if spec.get("require_transparency") and not stats["transparent_pixels"]:
                    errors.append(f"{raw}: transparency required, none found")
                if stats["opaque_pixels"] == 0 and kind != "mask_png":
                    errors.append(f"{raw}: blank PNG: no nontransparent pixels")
                if "max_colors" in spec and stats["unique_colors"] > spec["max_colors"]:
                    errors.append(f"{raw}: color limit exceeded ({stats['unique_colors']}>{spec['max_colors']})")
                if spec.get("binary_alpha", True) and stats["partial_alpha_pixels"]:
                    warnings.append(f"{raw}: {stats['partial_alpha_pixels']} partial-alpha pixels; review for intentional FX/AA")
                if allowed is not None and stats["off_palette_colors"]:
                    errors.append(f"{raw}: off-palette colors {stats['off_palette_colors'][:10]}")
                if stats["unique_colors"] < 2 and kind not in {"mask_png"}:
                    warnings.append(f"{raw}: one-color/flat image may be a placeholder; visual review needed")
            elif kind == "spritesheet_json":
                data = json.loads(path.read_text(encoding="utf8"))
                sheet = safe_file(root, spec.get("sheet_path", ""))
                if not sheet.is_file():
                    errors.append(f"{raw}: referenced sheet missing: {sheet}")
                else:
                    with Image.open(sheet) as png:
                        errors.extend(inspect_sheet_metadata(data, png.size))
            elif kind == "godot_spriteframes":
                body = path.read_text(encoding="utf8")
                if '[gd_resource type="SpriteFrames"' not in body or "[resource]" not in body:
                    errors.append(f"{raw}: not a valid-looking SpriteFrames text resource")
                if "res://" not in body:
                    warnings.append(f"{raw}: missing res:// texture path; check Godot import")
            elif kind in {"slices_json", "metadata_json"}:
                _ = json.loads(path.read_text(encoding="utf8"))
            else:
                errors.append(f"Unsupported file kind: {kind!r}")
            evidence.append(item)
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            errors.append(f"{raw}: {exc}")

    animations = manifest.get("animations", [])
    if not isinstance(animations, list):
        errors.append("animations must be list")
        animations = []
    for anim in animations:
        tag = anim.get("tag", "<unknown>")
        frame_files = anim.get("frame_files", [])
        duration = anim.get("durations_ms", [])
        if not frame_files or len(frame_files) != len(duration):
            errors.append(f"animation {tag}: frame_files/durations_ms missing or unequal")
            continue
        if any(not isinstance(d, (int, float)) or d <= 0 for d in duration):
            errors.append(f"animation {tag}: duration must be positive ms")
        hashes = []
        dimensions = set()
        for name in frame_files:
            try:
                p = safe_file(root, name)
                if not p.is_file():
                    errors.append(f"animation {tag}: missing frame {name}")
                    continue
                with Image.open(p) as image:
                    if image.format != "PNG":
                        errors.append(f"animation {tag}: frame is not PNG: {name}")
                    dimensions.add(image.size)
                    hashes.append(hashlib.sha256(image.convert("RGBA").tobytes()).hexdigest())
            except (OSError, ValueError) as exc:
                errors.append(f"animation {tag}: {exc}")
        if len(dimensions) > 1:
            errors.append(f"animation {tag}: inconsistent frame dimensions {sorted(dimensions)}")
        if len(hashes) > 1 and not anim.get("allow_identical_adjacent", False):
            pairs = [i for i in range(len(hashes) - 1) if hashes[i] == hashes[i + 1]]
            if pairs:
                warnings.append(f"animation {tag}: identical adjacent frames {pairs}; verify intentional holds")
        if len(hashes) > 1 and anim.get("loop") and hashes[0] == hashes[-1]:
            warnings.append(f"animation {tag}: duplicated loop endpoint; check timing seam")
        if len(set(hashes)) == 1 and len(hashes) > 1:
            errors.append(f"animation {tag}: all frames identical; animation placeholder")

    review = manifest.get("review", {})
    if not isinstance(review, dict):
        errors.append("review must be a JSON object")
        review = {}
    blockers = review.get("blockers", [])
    if not isinstance(blockers, list):
        errors.append("review.blockers must be a list")
        blockers = ["INVALID_BLOCKER_LIST"]
    if not review.get("mcp_readback_ok", False):
        warnings.append("Native source header only; successful Malloy/Aseprite readback not verified")
    if not review.get("art_approved", False):
        warnings.append("Art approval pending: technical PASS is not artistic approval")
    if not review.get("godot_imported", False):
        warnings.append("Godot import/playback not verified")
    if blockers:
        warnings.append(f"Art review has {len(blockers)} unresolved BLOCKER(s): release prohibited")
    # These are user-supplied review attestations, not cryptographically verifiable facts.
    # Do not turn mere image/header parsing into a claim of actual MCP or Godot testing.
    review_attested = all((
        review.get("mcp_readback_ok") is True,
        review.get("art_approved") is True,
        review.get("godot_imported") is True,
        isinstance(review.get("evidence"), list) and bool(review["evidence"]),
        not blockers,
    ))
    result = {"schema_version": "aseprite_master.validation.v1", "asset_id": manifest.get("asset_id"),
              "technical_passed": not errors,
              "release_ready": not errors and review_attested,
              "release_attestation_self_reported": True,
              "errors": errors, "warnings": warnings, "evidence": evidence}
    return result



# Backward compatibility: the v2 multi-engine contract reuses the original v1
# raster and Aseprite header validator, then adds independent engine gates.
_validate_v1 = validate
VALID_TARGETS = frozenset({"godot4", "unity6"})


def _unity_import_report(report_path: Path, source_path: Path, engine: dict[str, Any]) -> list[str]:
    """Evaluate an Editor-authored JSON report. Cannot authenticate the author."""
    problems: list[str] = []
    try:
        data = json.loads(report_path.read_text(encoding="utf8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        return [f"Unity import report unreadable: {exc}"]
    if not isinstance(data, dict):
        return ["Unity import report must be an object"]
    if data.get("schema_version") != "aseprite_master.unity_import_audit.v1":
        problems.append("Unity import report schema_version invalid")
    if data.get("status") != "PASS" or data.get("errors"):
        problems.append("Unity import report does not declare PASS with zero errors")
    asset = data.get("asset_path")
    if not isinstance(asset, str) or not asset.startswith("Assets/") or not asset.lower().endswith((".aseprite", ".ase")):
        problems.append("Unity report asset_path must be an Assets/.../.aseprite file")
    if isinstance(asset, str) and Path(asset).name != source_path.name:
        problems.append("Unity report asset filename does not match original Aseprite source")
    if not isinstance(data.get("source_sha256"), str) or data["source_sha256"].lower() != checksum(source_path):
        problems.append("Unity report source_sha256 differs from original Aseprite source")
    if engine.get("delivery_route", "native_aseprite_importer") == "native_aseprite_importer":
        importer = data.get("importer_type", "")
        if not isinstance(importer, str) or "aseprite" not in importer.lower():
            problems.append("Unity import report does not identify the Aseprite importer")
    if not isinstance(data.get("sprite_count"), int) or data["sprite_count"] < 1:
        problems.append("Unity import report lacks imported Sprite assets")
    needs_clips = engine.get("require_animation", True)
    if needs_clips and (not isinstance(data.get("animation_clip_count"), int) or data["animation_clip_count"] < 1):
        problems.append("Unity import report lacks AnimationClips required by manifest")
    version = data.get("editor_version", "")
    expected_branch = engine.get("editor_branch", "6000.6")
    if not isinstance(version, str) or not version.startswith(str(expected_branch) + "."):
        problems.append(f"Unity Editor version must match requested {expected_branch}.x branch")
    if isinstance(version, str) and version.startswith("6000.6."):
        import re
        patch = re.match(r"6000\.6\.(\d+)f\d+", version)
        if patch and int(patch.group(1)) < 8:
            problems.append("Unity 6000.6 Editor earlier than 6000.6.8f1 security baseline")
    if engine.get("render_pipeline") == "urp2d" and "Universal" not in str(data.get("render_pipeline", "")):
        problems.append("Unity report does not identify Universal Render Pipeline")
    if data.get("scene_playback_verified") is True:
        # The included Editor probe is read-only and deliberately does NOT test scene
        # playback, so this flag on its report is suspicious, not proof.
        problems.append("Unity Editor import probe unexpectedly claims scene playback")
    return problems


def validate(manifest: dict[str, Any], root: Path) -> dict[str, Any]:
    """Check v1 manifests unchanged, and v2 multi-engine contracts independently."""
    if manifest.get("schema_version") != "aseprite_master.asset_manifest.v2":
        return _validate_v1(manifest, root)
    # Validate common raster/export files with the proven legacy logic. Unity Editor
    # diagnostic JSON is evaluated separately, not passed off as an ordinary image.
    compatible = dict(manifest)
    compatible["schema_version"] = "aseprite_master.asset_manifest.v1"
    compatible["files"] = [
        f for f in manifest.get("files", [])
        if not isinstance(f, dict) or f.get("kind") != "unity_import_audit_json"
    ] if isinstance(manifest.get("files"), list) else []
    compatible["review"] = {"art_approved": False, "godot_imported": False}
    result = _validate_v1(compatible, root)
    result["schema_version"] = "aseprite_master.validation.v2"
    errors, warnings = result["errors"], result["warnings"]
    # Legacy review warnings belong to v1 only; replace them with target-aware warnings.
    warnings[:] = [x for x in warnings if not any(p in x for p in (
        "Art approval pending", "Godot import/playback not verified", "Native source header only"
    ))]
    targets = manifest.get("targets")
    if not isinstance(targets, list) or not targets or any(not isinstance(t, str) for t in targets):
        errors.append("v2 targets must be non-empty list of engine IDs")
        targets = []
    elif len(set(targets)) != len(targets):
        errors.append("v2 targets contains duplicate engines")
    for t in targets:
        if t not in VALID_TARGETS:
            errors.append(f"Unsupported engine target: {t!r}")
    engines = manifest.get("engines", {})
    if not isinstance(engines, dict):
        errors.append("v2 engines must be a mapping")
        engines = {}
    rev = manifest.get("review", {})
    if not isinstance(rev, dict):
        errors.append("v2 review must be a JSON object")
        rev = {}
    blockers = rev.get("blockers", [])
    if not isinstance(blockers, list):
        errors.append("v2 review.blockers must be a list")
        blockers = ["INVALID"]
    source_path = None
    try:
        source_path = safe_file(root, manifest.get("source_aseprite", ""))
        declared_sha = manifest.get("source_sha256")
        if not isinstance(declared_sha, str) or len(declared_sha) != 64 or any(c not in "0123456789abcdef" for c in declared_sha.lower()):
            errors.append("v2 source_sha256 must be an actual 64-character SHA-256")
        elif source_path.is_file() and checksum(source_path) != declared_sha.lower():
            errors.append("v2 source_sha256 does not match original source")
    except (ValueError, OSError) as exc:
        errors.append(f"v2 source path: {exc}")
    common_files = [f.get("kind") for f in compatible["files"] if isinstance(f, dict)]
    status = {}
    for target in targets:
        engine = engines.get(target)
        if not isinstance(engine, dict):
            errors.append(f"engine {target}: missing contract")
            engine = {}
        declared_import = engine.get("imported") is True
        declared_playback = engine.get("playback_verified") is True
        evidence = engine.get("evidence", [])
        if not isinstance(evidence, list):
            errors.append(f"engine {target}: evidence must be a list")
            evidence = []
        valid_evidence = False
        for raw in evidence:
            try:
                q = safe_file(root, raw)
                if q.is_file() and q.stat().st_size > 0:
                    valid_evidence = True
                else:
                    errors.append(f"engine {target}: missing evidence {raw}")
            except (ValueError, OSError) as exc:
                errors.append(f"engine {target}: evidence path {exc}")
        report_ok = False
        if target == "unity6":
            route = engine.get("delivery_route", "native_aseprite_importer")
            if route not in {"native_aseprite_importer", "png_json_fallback"}:
                errors.append(f"engine unity6: unsupported delivery_route {route!r}")
            elif route == "png_json_fallback":
                warnings.append("Unity PNG/JSON fallback needs independently verified Sprite slicing and AnimationClip generation; native .aseprite probe cannot certify this route")
            report_name = engine.get("import_audit_report")
            if report_name:
                try:
                    rp = safe_file(root, report_name)
                    if not rp.is_file():
                        warnings.append(f"Unity import report not found: {report_name}")
                    elif source_path is not None and source_path.is_file():
                        report_errors = _unity_import_report(rp, source_path, engine)
                        errors.extend(report_errors)
                        report_ok = not report_errors
                        result["evidence"].append({"kind": "unity_import_audit_json", "path": report_name, "sha256": checksum(rp)})
                except (ValueError, OSError) as exc:
                    errors.append(f"Unity report: {exc}")
            elif declared_import:
                warnings.append("Unity imported=true without Editor import report; cannot accept gate")
            if not report_ok:
                warnings.append("Unity Editor import not verified by supplied probe")
        elif target == "godot4":
            route = engine.get("delivery_route", "malloy_spriteframes")
            if route == "malloy_spriteframes" and "godot_spriteframes" not in common_files:
                errors.append("Godot delivery_route=malloy_spriteframes requires a .tres artifact")
            elif route not in {"malloy_spriteframes", "png_frames", "tileset_atlas"}:
                errors.append(f"engine godot4: unsupported delivery_route {route!r}")
            if declared_import and not valid_evidence:
                warnings.append("Godot imported=true but no evidence file provided")
            report_ok = declared_import
        accepted = (declared_import and declared_playback and valid_evidence
                    and (report_ok and engine.get("delivery_route", "native_aseprite_importer") == "native_aseprite_importer" if target == "unity6" else True))
        status[target] = {"imported": declared_import, "playback_verified": declared_playback,
                          "evidence_file_present": valid_evidence, "import_probe_valid": report_ok,
                          "ready_attested": accepted,
                          "status": "READY_ATTESTED" if accepted else "NOT_VERIFIED"}
    review_evidence = rev.get("evidence", [])
    review_present = False
    if isinstance(review_evidence, list):
        for item in review_evidence:
            try:
                file = safe_file(root, item)
                if file.is_file() and file.stat().st_size > 0:
                    review_present = True
                else:
                    errors.append(f"art review missing evidence {item}")
            except (ValueError, OSError) as exc:
                errors.append(f"art review invalid evidence: {exc}")
    else:
        errors.append("art review evidence must be a list")
    art_ready = (rev.get("art_approved") is True and rev.get("mcp_readback_ok") is True
                 and not blockers and review_present)
    if not art_ready:
        warnings.append("v2 artistic approval/MCP readback/review evidence incomplete")
    if blockers:
        warnings.append(f"v2 unresolved art blockers: {len(blockers)}")
    result["target_engines"] = targets
    result["engine_ready"] = status
    result["art_ready_attested"] = art_ready
    result["technical_passed"] = not errors
    result["release_ready"] = bool(targets) and not errors and art_ready and all(
        status.get(t, {}).get("ready_attested", False) for t in targets
    )
    result["release_attestation_self_reported"] = True
    return result

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--root", default=None, help="Explicit workspace root; defaults to manifest parent")
    parser.add_argument("--report", default=None, help="Write JSON report (optional)")
    args = parser.parse_args()
    manifest_path = Path(args.manifest).resolve()
    if not manifest_path.is_file():
        parser.error(f"Manifest not found: {manifest_path}")
    manifest = json.loads(manifest_path.read_text(encoding="utf8"))
    root = Path(args.root).resolve() if args.root else manifest_path.parent
    result = validate(manifest, root)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    if args.report:
        Path(args.report).write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf8")
    return 0 if result["technical_passed"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
