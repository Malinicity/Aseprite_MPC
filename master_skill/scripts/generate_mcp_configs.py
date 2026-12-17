#!/usr/bin/env python3
"""Generate review-only Malloy MCP config fragments for five desktop agent hosts.

Does not execute commands, change client settings, install packages, or verify binaries.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path, PureWindowsPath


def is_absolute_cross_platform(value: str) -> bool:
    return bool(value) and (Path(value).is_absolute() or PureWindowsPath(value).is_absolute())


def validate_external_path(value: str, flag: str) -> str:
    if not isinstance(value, str) or not is_absolute_cross_platform(value):
        raise ValueError(f"{flag} must be an absolute path valid on the target host: {value!r}")
    if '\x00' in value or '\n' in value or '\r' in value:
        raise ValueError(f"{flag} contains a forbidden control character")
    if re.search(r'(^|[\\/])\.\.([\\/]|$)', value):
        raise ValueError(f"{flag} must not contain traversal components")
    return value


def build_config_fragments(checkout: str, aseprite_exe: str, workspace: str) -> dict[str, str]:
    checkout = validate_external_path(checkout, '--checkout')
    aseprite_exe = validate_external_path(aseprite_exe, '--aseprite-exe')
    workspace = validate_external_path(workspace, '--workspace')
    env = {"ASEPRITE_PATH": aseprite_exe, "ASEPRITE_MCP_WORKSPACE": workspace,
           "ASEPRITE_MCP_ALLOW_ABSOLUTE": "0"}
    args = ['--directory', checkout, 'run', 'aseprite-mcp']
    simple = {"mcpServers": {"aseprite": {"command": "uv", "args": args, "env": env}}}
    opencode = {"$schema": "https://opencode.ai/config.json", "mcp": {"servers": {"aseprite": {
        "type": "local", "command": ['uv', *args], "environment": env, "codemode": True
    }}}}
    as_json = lambda obj: json.dumps(obj, indent=2, ensure_ascii=False) + '\n'
    # toml via JSON-encoded strings; valid TOML basic strings are a superset for this subset.
    toml = ('[mcp_servers.aseprite]\n'
            'command = "uv"\n'
            'args = '+json.dumps(args, ensure_ascii=False)+'\n'
            'startup_timeout_sec = 30\n'
            '[mcp_servers.aseprite.env]\n' + ''.join(
                f'{k} = {json.dumps(v, ensure_ascii=False)}\n' for k, v in env.items()))
    # YAML double-quoted JSON string scalars are valid YAML 1.2 strings.
    hermes = ('mcp_servers:\n  aseprite:\n    command: "uv"\n    args:\n'
              + ''.join(f'      - {json.dumps(a, ensure_ascii=False)}\n' for a in args)
              + '    env:\n' + ''.join(f'      {k}: {json.dumps(v, ensure_ascii=False)}\n' for k, v in env.items())
              + '    supports_parallel_tool_calls: false\n')
    return {
        'claude-desktop.mcp.json': as_json(simple),
        'antigravity.mcp.json': as_json(simple),
        'codex.mcp.toml': toml,
        'opencode.mcp.json': as_json(opencode),
        'hermes.mcp.yaml': hermes,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--checkout', required=True, help='Absolute local path to the inspected Malloy checkout')
    parser.add_argument('--aseprite-exe', required=True, help='Absolute path to Aseprite executable on client host')
    parser.add_argument('--workspace', required=True, help='Absolute path to dedicated Aseprite workspace')
    parser.add_argument('--output', required=True, help='New/empty directory for snippets only')
    parser.add_argument('--require-existing-paths', action='store_true', help='Check source checkout, executable and workspace exist on the same OS')
    args = parser.parse_args(argv)
    try:
        fragments = build_config_fragments(args.checkout, args.aseprite_exe, args.workspace)
        target = Path(args.output).expanduser()
        if not target.is_absolute():
            raise ValueError('--output must be absolute')
        if target.is_symlink():
            raise ValueError('--output cannot be a symlink')
        if target.exists() and any(target.iterdir()):
            raise ValueError('--output must be a NEW or EMPTY directory; existing contents will not be overwritten')
        if args.require_existing_paths:
            checkout, exe, workspace = (Path(x) for x in (args.checkout, args.aseprite_exe, args.workspace))
            if not (checkout / 'pyproject.toml').is_file():
                raise ValueError('Malloy checkout is missing pyproject.toml')
            if not exe.is_file():
                raise ValueError('Aseprite executable not found')
            if not workspace.is_dir():
                raise ValueError('Workspace directory not found')
        target.mkdir(parents=True, exist_ok=True)
        for name, body in fragments.items():
            (target / name).write_text(body, encoding='utf-8')
        (target / 'README.txt').write_text(
            'Review-only Malloy MCP snippets. Do NOT replace an existing client config wholesale.\n'
            'Merge the aseprite entry into the native configuration. Restart/reload client and run health_check.\n'
            'Claude Desktop SKILL ZIP upload is separate from configuring its MCP server.\n'
            'Hermes using WSL needs Linux-side absolute paths, not C:\\ paths.\n'
            'This generator did NOT run, install, or verify any software.\n', encoding='utf-8')
        print(f'Generated {len(fragments)} MCP fragments under {target}. Settings unchanged.')
        return 0
    except (OSError, ValueError) as exc:
        print(f'ERROR: {exc}', file=sys.stderr)
        return 2

if __name__ == '__main__':
    raise SystemExit(main())
