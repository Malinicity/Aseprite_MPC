#!/usr/bin/env python3
"""Read-only structural preflight for Unity 6 projects. No Unity Editor invocation.

This is NOT an import, rendering, scene, package compatibility or visual QA test.
"""
from __future__ import annotations
import argparse
import json
import re
from pathlib import Path
from typing import Any

PACKAGES = {
    "com.unity.2d.aseprite": "Aseprite native importer",
    "com.unity.render-pipelines.universal": "URP (not proof 2D Renderer is selected)",
    "com.unity.2d.tilemap.extras": "RuleTile / tilemap brushes (optional)",
    "com.unity.2d.animation": "2D skeletal animation (optional)",
}
MIN_SAFE_6000_6_PATCH = 8  # 2026-11-07 Unity bulletin: 6000.6.8f1 fixes earlier vulnerability


def read_json(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {}
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"{path.name} must contain an object")
    return value


def audit_project(root: Path, require_urp: bool = True, require_tiles: bool = False) -> dict[str, Any]:
    root = root.resolve()
    errors: list[str] = []
    warnings: list[str] = []
    seen: list[dict[str, str | bool | None]] = []
    version_path = root / "ProjectSettings" / "ProjectVersion.txt"
    raw = version_path.read_text(encoding="utf8") if version_path.is_file() else ""
    match = re.search(r"(?m)^m_EditorVersion:\s*(\S+)", raw)
    version = match.group(1) if match else None
    if not version:
        errors.append("ProjectSettings/ProjectVersion.txt missing/invalid; cannot identify Unity Editor")
    elif not re.fullmatch(r"6000\.\d+\.\d+f\d+", version):
        warnings.append(f"Editor {version}: not a known stable Unity 6 release format; verify manually")
    else:
        v = re.fullmatch(r"6000\.(\d+)\.(\d+)f\d+", version)
        if v and int(v.group(1)) == 6 and int(v.group(2)) < MIN_SAFE_6000_6_PATCH:
            errors.append(f"Unity {version} predates security-patched 6000.6.8f1; update before production")
        if v and int(v.group(1)) not in (3, 6):
            warnings.append(f"Unity {version}: this skill's tested documentation baseline is 6000.6 and compatibility reference 6000.3 LTS")
    try:
        locked = read_json(root / "Packages" / "packages-lock.json")
        declared = read_json(root / "Packages" / "manifest.json")
    except (ValueError, OSError, json.JSONDecodeError) as exc:
        errors.append(f"Package manifest unreadable: {exc}")
        locked, declared = {}, {}
    locked_deps = locked.get("dependencies", {}) if isinstance(locked.get("dependencies", {}), dict) else {}
    decl_deps = declared.get("dependencies", {}) if isinstance(declared.get("dependencies", {}), dict) else {}
    if not locked_deps:
        warnings.append("Packages/packages-lock.json absent/empty: package versions not resolved or not accessible")
    for ident, desc in PACKAGES.items():
        entry = locked_deps.get(ident)
        version_value = entry.get("version") if isinstance(entry, dict) else None
        is_declared = ident in decl_deps
        seen.append({"id": ident, "description": desc, "version": version_value, "declared": is_declared})
        if ident == "com.unity.2d.aseprite" and not (entry or is_declared):
            errors.append("Missing com.unity.2d.aseprite; native .aseprite import cannot be assumed")
        if ident == "com.unity.render-pipelines.universal" and require_urp and not (entry or is_declared):
            errors.append("No URP package in project; URP 2D lighting/PixelPerfect cannot be assumed")
        if ident == "com.unity.2d.tilemap.extras" and require_tiles and not (entry or is_declared):
            errors.append("Requested RuleTile workflow, com.unity.2d.tilemap.extras is missing")
    warnings.append("URP package presence cannot prove active 2D Renderer; inspect RenderPipelineAsset in Unity Editor")
    warnings.append("Package version list does not prove native importer compiles or any sprite/AnimationClip imported")
    aseprite_files = []
    assets = root / "Assets"
    if assets.is_dir():
        for p in assets.rglob("*"):
            if p.is_file() and p.suffix.lower() in (".ase", ".aseprite"):
                aseprite_files.append(p.relative_to(root).as_posix())
                if len(aseprite_files) > 10000:
                    warnings.append("Asset listing truncated after 10000 Aseprite files")
                    break
    else:
        errors.append("Assets/ folder missing")
    if not aseprite_files:
        warnings.append("No .aseprite/.ase source under Assets; no native-import assets available to test")
    return {"schema_version": "aseprite_master.unity_project_preflight.v1",
            "project_path": str(root), "unity_editor_version": version,
            "packages": seen, "aseprite_source_files": aseprite_files,
            "technical_preflight_passed": not errors, "editor_runtime_tested": False,
            "errors": errors, "warnings": warnings}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--project", required=True, help="Path to Unity project root (Assets/, ProjectSettings/)")
    ap.add_argument("--no-urp", action="store_true", help="Allow Built-in or unknown pipeline (disables URP package requirement only)")
    ap.add_argument("--require-tiles", action="store_true")
    ap.add_argument("--output", help="Optional JSON report, written outside the project as selected")
    a = ap.parse_args()
    report = audit_project(Path(a.project), require_urp=not a.no_urp, require_tiles=a.require_tiles)
    data = json.dumps(report, ensure_ascii=False, indent=2)
    print(data)
    if a.output:
        Path(a.output).write_text(data + "\n", encoding="utf8")
    return 0 if report["technical_preflight_passed"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
