// Aseprite_MasterSkill v3.0: optional Unity Editor probe.
// Original implementation. Put into Assets/Editor only in a USER-AUTHORIZED Unity project.
// Does not edit sprites or import settings. Writes report outside Assets/ to <project>/AsepriteMasterQA/.
#if UNITY_EDITOR
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

namespace AsepriteMasterSkill
{
    [Serializable]
    internal sealed class ImportAuditReport
    {
        public string schema_version = "aseprite_master.unity_import_audit.v1";
        public string status;
        public string asset_path;
        public string source_sha256;
        public string editor_version;
        public string importer_type;
        public string render_pipeline;
        public int sprite_count;
        public int animation_clip_count;
        public int prefab_count;
        public bool requires_animation;
        public string[] sprite_names;
        public string[] animation_names;
        public string[] errors;
        public string[] warnings;
        public string generated_utc;
        public bool scene_playback_verified = false; // This probe NEVER claims play-mode verification.
    }

    internal static class AsepriteMasterImportAudit
    {
        [MenuItem("Tools/Aseprite Master/Audit Selected Aseprite - Animated")]
        private static void AuditAnimated() => Audit(true);

        [MenuItem("Tools/Aseprite Master/Audit Selected Aseprite - Static or Tiles")]
        private static void AuditStatic() => Audit(false);

        private static void Audit(bool requireAnimation)
        {
            var errors = new List<string>();
            var warnings = new List<string>();
            string assetPath = AssetDatabase.GetAssetPath(Selection.activeObject);
            if (string.IsNullOrWhiteSpace(assetPath) ||
                !(assetPath.EndsWith(".aseprite", StringComparison.OrdinalIgnoreCase) ||
                  assetPath.EndsWith(".ase", StringComparison.OrdinalIgnoreCase)))
            {
                Debug.LogError("[Aseprite Master] Select an imported .aseprite/.ase asset in Project view.");
                return;
            }

            string projectRoot = Path.GetFullPath(Path.Combine(Application.dataPath, ".."));
            string sourcePath = Path.GetFullPath(Path.Combine(projectRoot, assetPath));
            if (!sourcePath.StartsWith(projectRoot + Path.DirectorySeparatorChar, StringComparison.OrdinalIgnoreCase) ||
                !File.Exists(sourcePath))
            {
                Debug.LogError("[Aseprite Master] Invalid/unavailable path within Unity project.");
                return;
            }

            var importer = AssetImporter.GetAtPath(assetPath);
            var loaded = AssetDatabase.LoadAllAssetsAtPath(assetPath);
            var sprites = loaded.OfType<Sprite>().ToArray();
            var clips = loaded.OfType<AnimationClip>().ToArray();
            var prefabs = loaded.OfType<GameObject>().ToArray();
            if (importer == null) errors.Add("AssetImporter missing for selected Aseprite asset");
            if (sprites.Length == 0) errors.Add("Unity produced no Sprite subassets from Aseprite file");
            if (requireAnimation && clips.Length == 0) errors.Add("Expected animation, but no AnimationClip subassets found");
            if (sprites.Any(s => s.texture != null && s.texture.filterMode != FilterMode.Point))
                warnings.Add("One or more imported Sprite textures do not use Point filtering");
            var ppu = sprites.Select(s => s.pixelsPerUnit).Distinct().ToArray();
            if (ppu.Length > 1) warnings.Add("Inconsistent pixelsPerUnit among imported Sprites");
            if (ppu.Length == 1 && Math.Abs(ppu[0] - 100f) < .001f)
                warnings.Add("PPU=100 may be default; compare to project style bible (not automatically an error)");

            var pipeline = GraphicsSettings.currentRenderPipeline;
            string pipelineName = pipeline == null ? "builtin" : pipeline.GetType().FullName;
            if (pipelineName.IndexOf("Universal", StringComparison.OrdinalIgnoreCase) < 0)
                warnings.Add("Active pipeline does not appear to be URP; verify Pixel Perfect and Light2D route");
            else
                warnings.Add("URP detected by type; active 2D Renderer and light settings still require Inspector verification");

            string hash;
            using (var sha = SHA256.Create())
            using (var file = File.OpenRead(sourcePath))
                hash = BitConverter.ToString(sha.ComputeHash(file)).Replace("-", "").ToLowerInvariant();

            var report = new ImportAuditReport
            {
                status = errors.Count == 0 ? "PASS" : "FAIL",
                asset_path = assetPath.Replace('\\', '/'),
                source_sha256 = hash,
                editor_version = Application.unityVersion,
                importer_type = importer == null ? "null" : importer.GetType().FullName,
                render_pipeline = pipelineName,
                sprite_count = sprites.Length,
                animation_clip_count = clips.Length,
                prefab_count = prefabs.Length,
                requires_animation = requireAnimation,
                sprite_names = sprites.Select(s => s.name).ToArray(),
                animation_names = clips.Select(c => c.name).ToArray(),
                errors = errors.ToArray(),
                warnings = warnings.ToArray(),
                generated_utc = DateTime.UtcNow.ToString("o")
            };

            var outputDir = Path.Combine(projectRoot, "AsepriteMasterQA");
            Directory.CreateDirectory(outputDir);
            string safeName = Path.GetFileNameWithoutExtension(sourcePath).Replace(" ", "_");
            string output = Path.Combine(outputDir, safeName + (requireAnimation ? "_animated" : "_static") + "_unity_audit.json");
            File.WriteAllText(output, JsonUtility.ToJson(report, true));
            Debug.Log($"[Aseprite Master] {report.status}; sprites={sprites.Length}, clips={clips.Length}; report={output}. Scene playback NOT verified by this probe.");
        }
    }
}
#endif
