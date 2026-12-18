#!/usr/bin/env python3
"""Static package, progressive-disclosure and cross-engine consistency audit.

This never runs an editor, GitHub code or a downloaded binary.
"""
from __future__ import annotations
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
REQUIRED = {
    "SKILL.md", "README.md", "LICENSE", "install.ps1", "agents/openai.yaml",
    "references/forensic-audit.md", "references/malloy-integration.md",
    "references/art-direction.md", "references/snes-hd-style.md",
    "references/eastward-cinematic-style.md", "references/tiles-biomes.md",
    "references/character-animation.md", "references/quality-gates.md",
    "references/godot-export.md", "references/source-provenance.md",
    "references/agent-architecture.md", "references/aseprite-troubleshooting.md",
    "references/portfolio-consistency.md", "references/engine-routing.md",
    "references/unity-6-export.md", "references/unity-pixel-lighting.md",
    "references/unity-tilemap-animation.md", "references/cross-engine-parity.md",
    "references/unity-research-audit.md", "references/style-profiles.md", "references/pgf-workflow.md", "references/visual-targets.md", "references/vector-pixel-art.md", "references/characters.md", "references/scene-tiles-ui.md",
    "scripts/validate_assets.py", "scripts/verify_skill.py", "scripts/audit_malloy_checkout.py",
    "scripts/audit_unity_project.py", "scripts/requirements.txt",
    "templates/art-brief.json", "templates/asset-manifest.json", "templates/review-report.json",
    "templates/style-bible.json", "examples/unity/Editor/AsepriteMasterImportAudit.cs",
    "reviews/art-direction-review-v3.md", "reviews/agent-mcp-engineering-review-v3.md",
    "reviews/forensic-consistency-v3.md", "tests/test_multi_engine.py",
    "references/production-workflow.md", "references/client-compatibility.md",
    "references/client-mcp-configuration.md", "references/client-runtime-gates.md",
    "references/client-security.md", "references/local-models-and-portability.md",
    "references/client-smoke-test.md", "scripts/verify_release_manifest.py", "tests/test_release_manifest.py", "release-file-hashes.json",
    "clients/generic/AGENT_INSTRUCTIONS.md", "clients/generic/README.md",
    "scripts/generate_mcp_configs.py", "scripts/check_client_capabilities.py",
    "scripts/install_skill.py", "templates/client-capability-report.json",
    "tests/test_portable_clients.py", "tests/test_portable_install.py",
    "reviews/client-forensic-audit-v4.md", "reviews/art-and-agent-review-v4.md",
    "reviews/release-audit-v4.json", "clients/mcp-examples/codex.mcp.toml",
    "clients/mcp-examples/claude-desktop.mcp.json", "clients/mcp-examples/antigravity.mcp.json",
    "clients/mcp-examples/opencode.mcp.json", "clients/mcp-examples/hermes.mcp.yaml"
}
REQUIRED_TOOLS = {
    "health_check", "create_sprite", "create_character_sprite", "draw_pixels",
    "draw_pixel_map", "create_tilemap_layer", "export_godot_spriteframes",
    "export_slice_metadata", "assess_sprite", "validate_loop",
    "render_preview", "get_sprite_info", "apply_operations",
}


def check() -> list[str]:
    problems = [f"MISSING {name}" for name in sorted(REQUIRED) if not (BASE / name).is_file()]
    if problems:
        return problems
    skill = (BASE / "SKILL.md").read_text(encoding="utf8")
    sections = skill.split("---", 2)
    if (len(sections) < 3 or not skill.startswith("---\n") or
            "name: aseprite-master-skill" not in sections[1] or
            BASE.name != "aseprite-master-skill"):
        problems.append("Invalid Agent Skills frontmatter / install directory")
    if "placeholder" not in skill.lower():
        problems.append("Missing placeholder gate")
    head = sections[1] if len(sections) > 2 else ""
    desc = re.search(r'^description: ["\']?(.+?)["\']?$', head, re.M)
    if desc is None or len(desc.group(1).strip('"\'')) > 200:
        problems.append('Portable description missing or exceeds Claude 200-char limit')
    if not re.search(r'^name: aseprite-master-skill$', head, re.M):
        problems.append('Non-portable skill identifier')
    if not all(c in skill.lower() for c in ('claude desktop', 'opencode', 'hermes')):
        problems.append('Skill lacks multi-client runtime routing')
    for name in ("godot4", "unity6", "both", "mcp_readback_ok", "render_preview", "validate_loop"):
        if name not in skill:
            problems.append(f"Skill core missing {name}")
    refs = list((BASE / "references").glob("*.md"))
    # Every referenced local md file must exist (plain refs and inline markdown links).
    docs = [BASE / "SKILL.md", BASE / "README.md", *refs,
            *list((BASE / "reviews").glob("*.md"))]
    for doc in docs:
        s = doc.read_text(encoding="utf8")
        relative = doc.relative_to(BASE)
        for ref in re.findall(r"`(references/[A-Za-z0-9_.-]+\.md)`", s):
            if not (BASE / ref).is_file():
                problems.append(f"Missing ref {relative}: {ref}")
        for href in re.findall(r"\]\(([^)]+)\)", s):
            if href.startswith(("http:", "https:", "#", "mailto:", "res://")):
                continue
            rel = href.split("#", 1)[0]
            if rel and not (doc.parent / rel).resolve().is_file():
                problems.append(f"Broken MD link in {relative}: {href}")
    for source in BASE.rglob("*.json"):
        if "__pycache__" in source.parts:
            continue
        try:
            json.loads(source.read_text(encoding="utf8"))
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            problems.append(f"Invalid JSON {source.relative_to(BASE)}: {exc}")
    template = json.loads((BASE / "templates/asset-manifest.json").read_text(encoding="utf8"))
    if (template.get("schema_version") != "aseprite_master.asset_manifest.v2" or
        template.get("targets") != ["godot4", "unity6"] or
        not all(k in template.get("engines", {}) for k in ("godot4", "unity6"))):
        problems.append("Multi-engine manifest v2 example invalid")
    tools_doc = (BASE / "references/malloy-integration.md").read_text(encoding="utf8")
    parts = tools_doc.split("## 165 herramientas, inventario corroborado con docs/TOOLS.md", 1)
    if len(parts) != 2:
        problems.append("Malloy tool inventory missing")
    else:
        category = parts[1].split("**Nota:**", 1)[0]
        tools = re.findall(r"`([a-z][a-z0-9_]*)`", category)
        if len(tools) != 165 or len(set(tools)) != 165:
            problems.append(f"Malloy inventory expected 165 distinct tools; got {len(tools)} / {len(set(tools))}")
        missing = REQUIRED_TOOLS - set(tools)
        if missing:
            problems.append(f"Malloy key tools not inventoried: {sorted(missing)}")
    # Avoid accidental literal duplication of entire paragraphs across references.
    duplicate = defaultdict(list)
    for ref in refs:
        for line_no, line in enumerate(ref.read_text(encoding="utf8").splitlines(), 1):
            line = line.strip()
            if len(line) > 180 and not line.startswith(("|", "http")):
                duplicate[line].append(f"{ref.name}:{line_no}")
    for text, locations in duplicate.items():
        if len(locations) > 1:
            problems.append(f"Repeated long paragraph in refs: {locations}")
    original_audit = (BASE / "references/forensic-audit.md").read_text(encoding="utf8")
    if "ebf1f2bc16d8a59211e03a7ed44b545699697270" not in original_audit:
        problems.append("Malloy pinned source commit missing")
    unity_audit = (BASE / "references/unity-research-audit.md").read_text(encoding="utf8")
    for needle in ("Unity-Technologies/skills", "6000.6.8f1", "com.unity.2d.aseprite", "5.0.2"):
        if needle not in unity_audit:
            problems.append(f"Unity audit lacking explicit evidence: {needle}")
    code = (BASE / "scripts/validate_assets.py").read_text(encoding="utf8")
    for needle in ("VALID_TARGETS", "unity_import_audit", "source_sha256", "release_attestation_self_reported"):
        if needle not in code:
            problems.append(f"Missing validator safeguard {needle}")
    for cl in ('Codex', 'ClaudeDesktop', 'ClaudeCode', 'Antigravity', 'OpenCode', 'Hermes'):
        if cl not in (BASE / 'scripts/install_skill.py').read_text(encoding='utf8'):
            problems.append(f'Installer missing client {cl}')
    compat = (BASE / 'references/client-compatibility.md').read_text(encoding='utf8')
    for needle in ('Codex Desktop', 'Claude Desktop', 'Antigravity', 'OpenCode', 'Hermes', 'WSL'):
        if needle not in compat:
            problems.append(f'Client compatibility reference missing {needle}')
    if 'SELF_REPORTED_ONLY' not in (BASE / 'scripts/check_client_capabilities.py').read_text(encoding='utf8'):
        problems.append('Client capability validator may overstate evidence')
    return problems


if __name__ == "__main__":
    problems = check()
    for problem in problems:
        print("FAIL:", problem)
    if problems:
        sys.exit(2)
    print(f"PASS: frontmatter, {len(REQUIRED)} required artifacts, links, JSON, 165 tools, engine isolation, duplication checks")
