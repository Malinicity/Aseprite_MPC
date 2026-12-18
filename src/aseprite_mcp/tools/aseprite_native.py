"""The official Aseprite Lua API and command manual, bundled with the server."""

from __future__ import annotations

from typing import Any

from ..app import mcp
from ..core.errors import ValidationFailed, WorkspaceError
from ..core.skill_data import skill_root


@mcp.tool()
def aseprite_manual_lookup(topic: str = "index") -> dict[str, Any]:
    """Query the official Aseprite Lua API & command manual bundled in this server.

    Use topic='index' to list all API topics and app.command.* references, or pass a
    topic such as 'sprite', 'layer', 'cel', 'tag', 'slice', 'tileset', 'palette',
    'image', 'ink', 'tool', or 'command/ConvolutionMatrix'.
    """
    root = (skill_root() / "references" / "aseprite_api" / "api").resolve()
    if not root.is_dir():
        raise WorkspaceError(f"Official Aseprite API manual directory not found: {root}")

    clean = topic.strip().lstrip("/").removesuffix(".md")
    if clean in ("", "index"):
        top_topics = sorted(p.stem for p in root.glob("*.md"))
        cmd_dir = root / "command"
        commands = sorted(p.stem for p in cmd_dir.glob("*.md")) if cmd_dir.is_dir() else []
        return {
            "topic": "index",
            "api_topics": top_topics,
            "commands": commands,
            "total_docs": len(top_topics) + len(commands),
        }

    if ":" in clean or "\x00" in clean or clean.startswith("\\"):
        raise ValidationFailed(f"Invalid manual topic: {topic!r}")

    candidate = (root / f"{clean}.md").resolve()
    if not candidate.is_relative_to(root):
        raise ValidationFailed(f"Topic escapes manual root: {topic!r}")
    if not candidate.is_file():
        # Case-insensitive fallback search across api/ and api/command/
        matches = [
            p for p in root.rglob("*.md")
            if p.stem.lower() == clean.lower() or f"command/{p.stem}".lower() == clean.lower()
        ]
        if not matches:
            raise ValidationFailed(
                f"Aseprite manual topic not found: {topic!r}. Use topic='index' to list them."
            )
        candidate = matches[0]

    return {
        "topic": str(candidate.relative_to(root)).replace("\\", "/").removesuffix(".md"),
        "content": candidate.read_text(encoding="utf-8"),
    }
