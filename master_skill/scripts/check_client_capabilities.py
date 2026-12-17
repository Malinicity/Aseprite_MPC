#!/usr/bin/env python3
"""Validate *self-reported* host capabilities, NEVER certify a real MCP session."""
from __future__ import annotations
import argparse
import json
from pathlib import Path

VALID_CLIENTS = {'codex', 'claude-desktop', 'claude-code', 'antigravity', 'opencode', 'hermes', 'generic'}
REQUIRED_TOOLS = {'health_check', 'get_sprite_info', 'create_sprite', 'draw_pixels', 'render_preview'}


def classify(report: dict) -> dict:
    if not isinstance(report, dict) or report.get('schema_version') != 'aseprite_master.client_capability.v1':
        raise ValueError('Invalid client report schema')
    if report.get('client') not in VALID_CLIENTS:
        raise ValueError('Unrecognized client')
    flags = ['skill_discovered', 'mcp_connected', 'mcp_health_ok', 'workspace_accessible', 'image_preview_visible_to_model']
    if any(type(report.get(key)) is not bool for key in flags):
        raise ValueError('All flags must be actual booleans')
    tools = report.get('tools_present')
    if not isinstance(tools, list) or any(not isinstance(t, str) for t in tools):
        raise ValueError('tools_present must be an array of tool names')
    missing = sorted(REQUIRED_TOOLS - set(tools))
    flags_missing = [k for k in flags if k != 'image_preview_visible_to_model' and not report[k]]
    if not report['skill_discovered']:
        state='SKILL_NOT_LOADED'
    elif not report['mcp_connected'] or 'health_check' in missing:
        state='BLOCKED_MCP'
    elif not report['mcp_health_ok'] or not report['workspace_accessible']:
        state='BLOCKED_EDITOR'
    elif missing:
        state='AUTHORING_NOT_VERIFIED'
    elif not report['image_preview_visible_to_model']:
        state='VISUAL_QA_BLOCKED'
    else:
        state='SELF_REPORTED_READY_FOR_RUNTIME_TEST'
    return {'state':state,'missing_required_tools':missing,'false_capability_flags':flags_missing,
            'evidence':'SELF_REPORTED_ONLY','certified':False,
            'note':'This script did NOT contact a client, Aseprite, or MCP.'}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--report',required=True)
    args=p.parse_args()
    data=json.loads(Path(args.report).read_text(encoding='utf-8'))
    print(json.dumps(classify(data),indent=2))

if __name__=='__main__': main()
