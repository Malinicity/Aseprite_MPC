#!/usr/bin/env python3
"""Static read-only audit of a *local* MalloyTheDev/aseprite-mcp checkout.

Does NOT import, execute, install or run third-party project source; useful for
version drift checks before releasing assets with a newly updated MCP.
"""
from __future__ import annotations

import argparse
import ast
import json
import re
import subprocess
from pathlib import Path

EXPECTED_DOC_COUNT = 165
AUDITED_SHA = "ebf1f2bc16d8a59211e03a7ed44b545699697270"


def audit(repo: Path) -> dict:
    repo = repo.resolve()
    docs = repo / "docs" / "TOOLS.md"
    source = repo / "src" / "aseprite_mcp" / "tools"
    issues: list[str] = []
    if not docs.is_file() or not source.is_dir():
        return {"passed": False, "issues": ["Not a Malloy checkout: missing docs/TOOLS.md or src/aseprite_mcp/tools"], "repo": str(repo)}
    doc_names = re.findall(r"^### `([a-z][a-z_0-9]*)`", docs.read_text(encoding="utf8"), flags=re.M)
    if len(doc_names) != EXPECTED_DOC_COUNT:
        issues.append(f"Tool reference changed from {EXPECTED_DOC_COUNT} to {len(doc_names)}; review skill adapters")
    if len(set(doc_names)) != len(doc_names):
        issues.append("Duplicate tool headings in docs/TOOLS.md")
    defs: set[str] = set()
    source_files: list[dict] = []
    for path in sorted(source.glob("*.py")):
        try:
            tree = ast.parse(path.read_text(encoding="utf8"))
        except (OSError, SyntaxError) as exc:
            issues.append(f"Cannot parse {path.name}: {exc}")
            continue
        names = [node.name for node in tree.body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))]
        defs.update(names)
        source_files.append({"path": path.name, "defs": len(names)})
    missing = sorted(set(doc_names) - defs)
    if missing:
        issues.append(f"Documented tool names absent from function definitions: {missing}")
    version = None
    pyproject = repo / "pyproject.toml"
    if pyproject.is_file():
        match = re.search(r'^version\s*=\s*"([^"]+)"', pyproject.read_text(encoding="utf8"), re.M)
        version = match.group(1) if match else None
    sha = None
    try:
        proc = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], check=False,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, timeout=5)
        if proc.returncode == 0:
            sha = proc.stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        pass
    if sha and sha != AUDITED_SHA:
        issues.append(f"Malloy commit drift: audited {AUDITED_SHA}, local {sha}; re-audit upstream changes")
    return {"passed": not issues, "repo": str(repo), "commit": sha,
            "audited_commit": AUDITED_SHA, "version": version,
            "documented_tool_count": len(doc_names), "source_module_count": len(source_files),
            "missing_tool_names": missing, "issues": issues,
            "limits": {"checked_files": ["docs/TOOLS.md", "src/aseprite_mcp/tools/*.py", "pyproject.toml"],
                       "warning": "Static definition coverage only; actual runtime registry + Aseprite must be health-checked."}}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True, help="Local MalloyTheDev aseprite-mcp source checkout")
    parser.add_argument("--report", help="Optional JSON output path")
    args = parser.parse_args()
    report = audit(Path(args.repo))
    s = json.dumps(report, indent=2, ensure_ascii=False)
    print(s)
    if args.report:
        Path(args.report).write_text(s + "\n", encoding="utf8")
    return 0 if report["passed"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
