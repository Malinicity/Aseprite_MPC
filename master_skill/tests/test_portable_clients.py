import json
import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from generate_mcp_configs import build_config_fragments, validate_external_path, main as generator_main
from check_client_capabilities import classify, VALID_CLIENTS


class ConfigGeneratorTests(unittest.TestCase):
    def setUp(self):
        self.configs=build_config_fragments('C:/Tools/aseprite-mcp','C:/Program Files/Aseprite/Aseprite.exe','C:/Art/Pixel Work')

    def test_five_clients(self):
        self.assertEqual(set(self.configs),{'claude-desktop.mcp.json','antigravity.mcp.json','codex.mcp.toml','opencode.mcp.json','hermes.mcp.yaml'})

    def test_claude_desktop_schema(self):
        p=json.loads(self.configs['claude-desktop.mcp.json'])
        self.assertEqual(p['mcpServers']['aseprite']['command'],'uv')
        self.assertEqual(p['mcpServers']['aseprite']['args'][:2],['--directory','C:/Tools/aseprite-mcp'])

    def test_antigravity_schema(self):
        p=json.loads(self.configs['antigravity.mcp.json'])
        self.assertIn('mcpServers',p)

    def test_codex_toml_parses(self):
        p=tomllib.loads(self.configs['codex.mcp.toml'])
        self.assertEqual(p['mcp_servers']['aseprite']['startup_timeout_sec'],30)
        self.assertEqual(p['mcp_servers']['aseprite']['env']['ASEPRITE_MCP_ALLOW_ABSOLUTE'],'0')

    def test_opencode_schema(self):
        p=json.loads(self.configs['opencode.mcp.json'])
        s=p['mcp']['servers']['aseprite']
        self.assertEqual(s['type'],'local')
        self.assertEqual(s['command'][0],'uv')
        self.assertIn('environment',s)

    def test_hermes_schema_structure(self):
        body=self.configs['hermes.mcp.yaml']
        self.assertIn('mcp_servers:\n  aseprite:',body)
        self.assertIn('supports_parallel_tool_calls: false',body)
        try:
            import yaml
        except ImportError:
            pass
        else:
            p=yaml.safe_load(body)
            self.assertEqual(p['mcp_servers']['aseprite']['command'],'uv')
            self.assertEqual(p['mcp_servers']['aseprite']['env']['ASEPRITE_MCP_ALLOW_ABSOLUTE'],'0')

    def test_paths_escaped(self):
        p=build_config_fragments(r'C:\Users\Edward\Projects\aseprite-mcp',r'C:\Program Files\Aseprite\Aseprite.exe',r'C:\Art\Pixeles')
        j=json.loads(p['claude-desktop.mcp.json'])
        self.assertEqual(j['mcpServers']['aseprite']['env']['ASEPRITE_PATH'],r'C:\Program Files\Aseprite\Aseprite.exe')
        tomllib.loads(p['codex.mcp.toml'])

    def test_relative_path_refused(self):
        with self.assertRaises(ValueError):
            build_config_fragments('relative', 'C:/Aseprite.exe','C:/Art')

    def test_traversal_refused(self):
        with self.assertRaises(ValueError):
            validate_external_path('C:/Art/../other','--workspace')

    def test_control_character_refused(self):
        with self.assertRaises(ValueError):
            validate_external_path('C:/Art\nmore','--workspace')

    def test_empty_output_directory(self):
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/'config-output'
            status=generator_main(['--checkout','C:/Tools/aseprite-mcp','--aseprite-exe','C:/Aseprite.exe','--workspace','C:/Art','--output',str(path)])
            self.assertEqual(status,0)
            self.assertEqual(len(list(path.glob('*.json'))),3)
            self.assertTrue((path/'README.txt').is_file())

    def test_nonempty_output_refused(self):
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/'existing';path.mkdir();(path/'other-file').write_text('untouched')
            status=generator_main(['--checkout','C:/Tools/aseprite-mcp','--aseprite-exe','C:/Aseprite.exe','--workspace','C:/Art','--output',str(path)])
            self.assertEqual(status,2)
            self.assertEqual((path/'other-file').read_text(),'untouched')


class ClientCapabilityTests(unittest.TestCase):
    def setUp(self):
        self.base={'schema_version':'aseprite_master.client_capability.v1','client':'codex','skill_discovered':True,'mcp_connected':True,'mcp_health_ok':True,'workspace_accessible':True,'image_preview_visible_to_model':True,
                   'tools_present':['health_check','get_sprite_info','create_sprite','draw_pixels','render_preview']}

    def test_supported_clients(self):
        self.assertEqual(VALID_CLIENTS,{'codex','claude-desktop','claude-code','antigravity','opencode','hermes','generic'})

    def test_never_certifies_even_when_all_true(self):
        data=classify(self.base)
        self.assertEqual(data['state'],'SELF_REPORTED_READY_FOR_RUNTIME_TEST')
        self.assertFalse(data['certified'])
        self.assertEqual(data['evidence'],'SELF_REPORTED_ONLY')

    def test_skill_not_loaded(self):
        self.base['skill_discovered']=False
        self.assertEqual(classify(self.base)['state'],'SKILL_NOT_LOADED')

    def test_mcp_missing(self):
        self.base['mcp_connected']=False
        self.assertEqual(classify(self.base)['state'],'BLOCKED_MCP')

    def test_health_failure(self):
        self.base['mcp_health_ok']=False
        self.assertEqual(classify(self.base)['state'],'BLOCKED_EDITOR')

    def test_tools_missing(self):
        self.base['tools_present'].remove('draw_pixels')
        self.assertEqual(classify(self.base)['state'],'AUTHORING_NOT_VERIFIED')

    def test_no_vision_blocks_qa(self):
        self.base['image_preview_visible_to_model']=False
        self.assertEqual(classify(self.base)['state'],'VISUAL_QA_BLOCKED')

    def test_string_false_is_invalid(self):
        self.base['mcp_connected']='false'
        with self.assertRaises(ValueError): classify(self.base)

    def test_unknown_client_is_invalid(self):
        self.base['client']='mystery'
        with self.assertRaises(ValueError): classify(self.base)

    def test_frontmatter_short_description(self):
        skill=(ROOT/'SKILL.md').read_text()
        head=skill.split('---',2)[1]
        lines=[line for line in head.splitlines() if line.startswith('description:')]
        self.assertEqual(len(lines),1)
        self.assertLessEqual(len(lines[0].split(':',1)[1].strip().strip('"')),200)


if __name__=='__main__':unittest.main()
