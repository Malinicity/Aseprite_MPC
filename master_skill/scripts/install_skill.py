#!/usr/bin/env python3
"""Transactional local Agent Skill installer for multiple compatible hosts.

Installs the skill directory only; no MCP files are edited. Python 3.10+.
"""
from __future__ import annotations
import argparse
import hashlib
import os
import shutil
import sys
import tempfile
import uuid
from pathlib import Path

NAME = 'aseprite-master-skill'
CLIENTS = {'Codex', 'ClaudeDesktop', 'ClaudeCode', 'Antigravity', 'OpenCode', 'Hermes'}
USER_LOCATIONS = {
    'Codex': Path('.agents/skills'),
    'ClaudeCode': Path('.claude/skills'),
    'Antigravity': Path('.gemini/config/skills'),
    'OpenCode': Path('.config/opencode/skills'),
    'Hermes': Path('.hermes/skills'),
}


def contents(root: Path) -> dict[str, str]:
    hashes = {}
    for p in sorted(root.rglob('*')):
        if '__pycache__' in p.parts or p.suffix == '.pyc' or '.pytest_cache' in p.parts:
            continue
        if p.is_symlink():
            raise ValueError(f'Symlink in skill is not allowed: {p}')
        if p.is_file():
            sha = hashlib.sha256(p.read_bytes()).hexdigest()
            hashes[p.relative_to(root).as_posix()] = sha
    return hashes


def destinations(clients: list[str], scope: str, home: Path, project_root: Path | None) -> list[Path]:
    expanded = sorted(CLIENTS) if 'All' in clients else clients
    invalid = set(expanded) - CLIENTS
    if invalid:
        raise ValueError(f'Unknown clients: {sorted(invalid)}')
    if scope == 'project' and (project_root is None or not project_root.is_dir()):
        raise ValueError('--project-root must identify an existing project directory')
    targets = set()
    for client in expanded:
        if client == 'ClaudeDesktop':
            continue   # ZIP upload to Customize > Skills; not a local path
        if scope == 'project':
            sub = Path('.claude/skills') if client == 'ClaudeCode' else Path('.agents/skills')
            targets.add(project_root / sub / NAME)
        else:
            targets.add(home / USER_LOCATIONS[client] / NAME)
    return sorted(targets, key=str)


def install(source: Path, targets: list[Path], *, replace: bool = False, dry_run: bool = False) -> dict:
    source = source.resolve()
    if not (source / 'SKILL.md').is_file() or f'name: {NAME}' not in (source / 'SKILL.md').read_text(encoding='utf8'):
        raise ValueError('Source does not identify Aseprite_MasterSkill')
    original = contents(source)
    if len(original) < 20:
        raise ValueError('Incomplete source skill')
    for target in targets:
        if target.is_symlink() or (hasattr(target, 'is_junction') and target.is_junction()):
            raise ValueError(f'Refusing symlinked/junction install destination: {target}')
        if target == source or source in target.parents or target in source.parents:
            raise ValueError(f'Refusing recursive source/destination: {target}')
        if target.exists():
            if not replace:
                raise FileExistsError(f'{target} exists. Use --replace explicitly to replace.')
            head = target / 'SKILL.md'
            if not head.is_file() or f'name: {NAME}' not in head.read_text(encoding='utf8'):
                raise ValueError(f'Existing destination does not identify the same skill: {target}')
    if dry_run:
        return {'installed': [], 'planned': [str(t) for t in targets], 'dry_run': True}
    records: list[dict] = []
    try:
        # Prepare/verify every copy before replacing any existing installation.
        for target in targets:
            target.parent.mkdir(parents=True, exist_ok=True)
            stage = Path(tempfile.mkdtemp(prefix='.aseprite-stage-', dir=target.parent))
            shutil.rmtree(stage)
            record = {'target': target, 'stage': stage, 'backup': None, 'old_moved': False, 'installed': False}
            records.append(record)
            shutil.copytree(source, stage, ignore=shutil.ignore_patterns('__pycache__', '*.pyc', '.pytest_cache'))
            if contents(stage) != original:
                raise RuntimeError(f'Hash or file inventory mismatch at {stage}')
        for record in records:
            target, stage = record['target'], record['stage']
            if target.exists():
                backup = target.parent / f'.aseprite-rollback-{uuid.uuid4().hex}'
                target.rename(backup)
                record['backup'] = backup
                record['old_moved'] = True
            stage.rename(target)
            record['installed'] = True
    except Exception:
        for record in reversed(records):
            target, backup = record['target'], record['backup']
            if record['installed'] and target.exists():
                shutil.rmtree(target)
            if record['old_moved'] and backup is not None and backup.exists():
                backup.rename(target)
        raise
    finally:
        for record in records:
            stage = record['stage']
            if stage.exists():
                shutil.rmtree(stage)
    # Backup cleanup must not trigger a rollback: a partial cleanup cannot be reversed.
    warnings=[]
    for record in records:
        backup=record['backup']
        if backup is not None and backup.exists():
            try: shutil.rmtree(backup)
            except OSError as e: warnings.append(f'Temporary rollback directory remains: {backup}: {e}')
    return {'installed': [str(t) for t in targets], 'planned': [], 'dry_run': False, 'warnings': warnings}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--clients', nargs='+', default=['Codex'], help='Codex ClaudeDesktop ClaudeCode Antigravity OpenCode Hermes All')
    parser.add_argument('--scope', choices=['user', 'project'], default='user')
    parser.add_argument('--project-root', type=Path)
    parser.add_argument('--home', type=Path, default=Path.home(), help='Home of the agent process (Windows vs WSL are separate)')
    parser.add_argument('--replace', action='store_true')
    parser.add_argument('--dry-run', action='store_true')
    args=parser.parse_args(argv)
    try:
        targets=destinations(args.clients, args.scope, args.home.expanduser().resolve(),
                             args.project_root.expanduser().resolve() if args.project_root else None)
        result=install(Path(__file__).resolve().parents[1],targets,replace=args.replace,dry_run=args.dry_run)
        for t in result['planned']:
            print('DRY RUN:',t)
        for t in result['installed']:
            print('INSTALLED:',t)
        for w in result.get('warnings',[]):
            print('WARNING:',w,file=sys.stderr)
        if 'ClaudeDesktop' in args.clients or 'All' in args.clients:
            print('CLAUDE DESKTOP: Import the separately packaged skill ZIP via Customize > Skills; configure MCP independently.')
        print('No MCP settings, binaries, or game projects were modified.')
        return 0
    except (OSError,ValueError,RuntimeError) as exc:
        print(f'INSTALL ERROR: {exc}',file=sys.stderr)
        return 2

if __name__=='__main__': raise SystemExit(main())
