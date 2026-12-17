"""Where the bundled MasterSkill documents live.

A source checkout has them in `master_skill/` at the repository root. A wheel has no
repository root, so the build copies the same directory into the package as
`aseprite_mcp/_master_skill` (see `force-include` in pyproject.toml). Resolving only the
first is what left every MasterSkill tool broken for a `uvx` install.
"""

from __future__ import annotations

from pathlib import Path

_PACKAGE_DIR = Path(__file__).resolve().parents[1]


def skill_root() -> Path:
    packaged = _PACKAGE_DIR / "_master_skill"
    if packaged.is_dir():
        return packaged
    return _PACKAGE_DIR.parents[1] / "master_skill"
