#!/usr/bin/env python3
"""Verify per-file SHA-256 inventory in release-file-hashes.json without trust in filenames."""
from __future__ import annotations
import hashlib
import json
import sys
from pathlib import Path

BASE=Path(__file__).resolve().parents[1]
MANIFEST='release-file-hashes.json'
IGNORED={'__pycache__','.pytest_cache'}


def local_inventory(base: Path) -> dict[str,str]:
    result={}
    for p in sorted(base.rglob('*')):
        if any(x in IGNORED for x in p.relative_to(base).parts) or p.suffix=='.pyc':
            continue
        if p.is_symlink():
            raise ValueError(f'Symlink disallowed in skill: {p}')
        if p.is_file() and p.name!=MANIFEST:
            result[p.relative_to(base).as_posix()]=hashlib.sha256(p.read_bytes()).hexdigest()
    return result


def verify(base: Path=BASE) -> list[str]:
    report=json.loads((base/MANIFEST).read_text(encoding='utf-8'))
    if report.get('schema_version')!='aseprite_master.package_sha256.v1':
        return ['Manifest schema wrong']
    expected=report.get('files')
    if not isinstance(expected,dict):return ['Manifest files must be an object']
    actual=local_inventory(base)
    problems=[]
    for k in sorted(set(expected)-set(actual)):problems.append(f'MISSING FILE {k}')
    for k in sorted(set(actual)-set(expected)):problems.append(f'UNLISTED FILE {k}')
    for k in sorted(set(actual)&set(expected)):
        if actual[k]!=expected[k]:problems.append(f'HASH MISMATCH {k}')
    return problems

if __name__=='__main__':
    problems=verify()
    for p in problems: print('FAIL:',p)
    if problems:sys.exit(2)
    print('PASS: file count and SHA-256 match release manifest')
