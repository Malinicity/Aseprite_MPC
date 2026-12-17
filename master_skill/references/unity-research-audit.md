# Investigación forense complementaria Unity 6.6 + pixel art | 2026-11-11

**Alcance:** inspección pública de fuentes primarias Unity, documentación Aseprite Importer y código/instrucciones de skills `Unity-Technologies/skills` con commit identificado. No se ejecutó Unity, Aseprite ni un proyecto real aquí; **no se certifica runtime**. La auditoría Malloy/Pebbly/Omer/Willibrandon preservada en `forensic-audit.md` sigue siendo aplicable al motor artístico.

## Versiones confirmadas, diferenciando versiones de paquete y del Editor

| Componente | Versión documentada para 6000.6 (11/11/2026) | Fuente | Certeza |
|---|---|---|---|
| Unity Editor, estable | `6000.6.8f1` (publicado 2026-11-03) | https://unity.com/releases/editor/whats-new/6000.6.8f1 | Alta, release oficial |
| Unity 6.7 | Beta a esta fecha; **no baseline production** | https://docs.unity.com/en-us/engine/6000.6/manual/unity2d/2d-urp/2d-index/2d-light-properties-explained (selector de versiones) | Alta |
| Unity 6.3 | LTS, soporte hasta diciembre 2027; **otro family de paquetes** | https://unity.com/releases/unity-6/support | Alta |
| 2D Aseprite Importer | `com.unity.2d.aseprite@6.0.0` | https://docs.unity.com/en-us/engine/6000.6/manual/packages-list/packages-all/pack-safe/com-unity-2d-aseprite | Alta |
| 2D Animation | `com.unity.2d.animation@16.0.1` | https://docs.unity.com/en-us/engine/6000.6/manual/packages-list/packages-all/pack-safe/com-unity-2d-animation | Alta |
| Tilemap Extras | `com.unity.2d.tilemap.extras@9.0.1` | https://docs.unity.com/en-us/engine/6000.6/manual/packages-list/packages-all/pack-safe/com-unity-2d-tilemap-extras | Alta |
| URP Pixel Perfect Camera | Integrada en URP 2D; **NO instalar paquete Built-in separado** | https://docs.unity.com/en-us/engine/6000.6/manual/unity2d/2d-urp/2d-pixelperfect | Alta |

**Advertencia de seguridad:** Unity documentó parches en `6000.6.8f1` para componentes afectados en anteriores builds 6.6; no recomendar downgrade a 6.6.5/6.6.7 sin evaluar el boletín. Fuente: https://gw-prd.hexagon.unity.com/security/unity-emudhra-compromise

## Aseprite Importer: pruebas de capacidades y límites

- El paquete admite directamente `.ase` / `.aseprite`. No depender de PNG/JSON salvo fallback. Alta (manual 6.6 paquete).
- Documentación de **versión 5.0.2** enumera RGBA/grayscale/indexed, grupos, cels enlazados, tags/loop, timings, Tileset. `Forward` y slices no soportadas según ESA versión; **la página 6.0 de funcionalidades no fue accesible en esta sesión**, por lo que requerimos inspeccionar `PackageCache/com.unity.2d.aseprite@6.0.0/Documentation~` o el Inspector antes de afirmar esos límites como definitivos de 6.0. Fuente: https://docs.unity.cn/Packages/com.unity.2d.aseprite%405.0/manual/AsepriteFeatures.html
- En 6.1 hubo cambios de auto-generation de Tilemap assets en PSD/Aseprite Importer; no asumir que toda modalidad `Tile Set` crea RuleTiles/colisiones. Fuente: https://docs.unity.com/en-us/engine/6000.5/manual/whats-new/unity61
- Default PPU 100, Point, None Compression, No Mip Maps documentados en importer antiguo 1.2; **son hipótesis de inspección, no default garantizado v6.0**. Fuente: https://docs.unity.cn/Packages/com.unity.2d.aseprite%401.2/manual/ImporterFeatures.html

## Auditoría de skills Unity Technologies (referencias, no código incluido)

**Repo:** https://github.com/Unity-Technologies/skills ; árbol de commit `60f95e6d4beaeacf4dfdff7829ec9b35008a0be0`. Se inspeccionaron instrucciones, ficheros y relaciones de:

1. `skills/2d-pixel-perfect/SKILL.md` (blob `47fcafab1ee5df5a7d766b29e47559da13b5658d`): confirma APIs URP `UnityEngine.Rendering.Universal.PixelPerfectCamera` y Built-in `UnityEngine.U2D.PixelPerfectCamera`, no instalarlas mezcladas; riesgo de jitter, snap y textura Point.
2. `skills/create-tile-palette-or-rule-tiles/SKILL.md` (blob `cdb069cf61805011dc6d1414e6762e6e87e4e3d2`): confirmar paquetes según versión, RuleTile no se crea por importar imagen, no adivinar API si hay diferencias por package.
3. `skills/sprite-editor/SKILL.md` (blob `70a1962389691f2e865951c8f7829d0dddd33d3e`): metadata de rect/pivot vive en importer; no manipular `.meta` a mano; chequeos de capacidad antes de cambiar pivotes.
4. `skills/manage-sprite-atlas/SKILL.md` (blob `79f352c168b0e65917ff07154ec3bf2d28c987f4`): distinguir SpriteAtlas V2 editor (`SpriteAtlasAsset`) vs runtime y prever build verificable, no atlas automático para cada PNG.
5. `skills/unity-package-management/SKILL.md` (blob `dbf6608c4dfe87b8e2755ca7662e23b4ce886864`): versiones del proyecto y package manager son verdad local, no introducir manifest-edit para forzar versión sin resolver dependencias.
6. `skills/urp-postprocessing/SKILL.md` (blob `0b809ca246986c334989272b74e4bad27916e6a7`): solo con URP detectado; no asumir que bloom/volumes preservan crispness.

No se incorporaron sus instrucciones literales ni archivos C#; lo que aparece en este master skill son reglas originales de interoperabilidad. **No se ejecutaron sus herramientas `unity command`** y no se presupone tener Unity CLI conectado al agente.

## Diseño gráfico SNES-HD, Eastward y Medeiros: aplicación Unity

- **Eastward/Pixpil:** entrevistas primarias: Aseprite para assets/animación, descomposición de edificios en piezas y mapas de relieve pintados con luz en su motor basado en MOAI. Generalización Unity válida: authoring de módulos + secondary textures normal/mask + sorting + 2D lights. **No** afirmación de equivalencia tecnológica. https://www.gamedeveloper.com/art/eastward-s-creators-share-insights-on-making-pixel-art-adventures ; https://eastwardgame.com/media/ ; https://www.gamedeveloper.com/business/road-to-the-igf-pixpil-s-i-eastward-i-
- **Saint11/Pedro Medeiros:** tutoriales de caminata top-down, vegetación, contornos, líquidos, parallax, rig y FX, CC BY 4.0. Sin distribuir sus GIFs. https://saint11.art/blog/pixel-art-tutorials/ ; https://github.com/saint11/Saint11Tutorials
- **SNES-HD original:** trabajar con rampas, grandes masas, clusters, línea selectiva, contraste de gameplay y resolución virtual bloqueada. No confundir con restricciones nativas SNES históricas. Las mismas reglas pictóricas aplican en Godot y Unity; la diferencia son filtros/lighting/PPU, no un perfil artístico nuevo.
- **Unity URP 2D:** `_NormalMap` y `_MaskTex` como secondary textures, con UV alineadas; `Sprite-Lit-Default`, lights y ShadowCaster2D. Normal maps añaden prepass por layer batch. Fuentes: https://docs.unity.com/en-us/engine/6000.6/manual/unity2d/2d-urp/2d-index/secondary-textures ; https://docs.unity.com/en-us/engine/6000.6/manual/unity2d/2d-urp/2d-index/2d-shadows
- **Optimización:** Light Batching Debugger, minimizar mezclas/layers que multiplican las render textures, no usar full-screen blur para resolver un pixel grid. Fuente: https://docs.unity.com/en-us/engine/6000.6/manual/unity2d/2d-urp/2d-index/2d-light-batching-debugger

## Hallazgos de riesgo añadidos (priorizados)

| ID | Severidad | Evidencia | Acción en master skill |
|---|---|---|---|
| U-01 | Alta | APIs Pixel Perfect URP/Built-in divergentes | Router detecta pipeline y bloquea configuración sin prueba |
| U-02 | Alta | Importer v5 slices no soportadas; v6 no verificado | No prometer pivots/hitboxes; metadata externa y prueba local |
| U-03 | Alta | Godot `.tres` no importable por Unity | Unity usa `.aseprite` directo o PNG/JSON adaptado |
| U-04 | Alta | 2D lights RGB no garantizan paleta SNES-HD | Tres modos lighting; QA cuantizado y pruebas de movimiento |
| U-05 | Media | Normal map depth pre-pass per layer batch | Perf guard y presupuesto por bioma |
| U-06 | Media | `Tile Set` no es RuleTile ni Collision2D | Contrato explícito Tilemap Extras/scene test |
| U-07 | Media | Unity editor/package latest puede cambiar | Revalidar en tiempo de ejecución y al actualizar proyecto |
| U-08 | Media | Uno de los dos motores sin editor ejecutado | Estado independiente por motor; no `RELEASE_READY` global |

## Estado y límites

Auditoría estática de documentación pública y algunos skills oficiales por blob; **no hubo proyecto Unity conectado ni runtime**. No se verificó código interno del package 6.0.0, su API `ScriptedImporter`, ni compile de ejemplos C#. Se suministra un probe de Unity Editor para verificar al instalarlo. Las fuentes del paquete original Malloy de v2 están en `forensic-audit.md`; los cambios de Unity no alteran esas 165 herramientas.
