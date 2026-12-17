# Motor objetivo, límites de cada contrato y salidas

Este archivo es la **única tabla de enrutamiento**. Los runbooks específicos no deben repetir aquí todo el pipeline P0–P8 del SKILL.

## Resolución de destino

1. Leer objetivo explícito `godot4`, `unity6` o `both`; no inferir motor por un path de ejemplo.
2. Cuando haya proyecto Unity, leer `ProjectSettings/ProjectVersion.txt` y `Packages/packages-lock.json`; confirmar URP y 2D Renderer desde el Editor. Cuando haya Godot, leer versión/proyecto y verificar formato de `.tres` con el motor.
3. La fuente de verdad visual es **un `.aseprite` versionado por asset**; los derivados pueden diferir. No «sincronizar» archivos manualmente sobre la marcha sin manifest y hashes.
4. Hacer preflight de los dos motores si el usuario pide ambos; si uno falta, terminar ese destino como `NOT_TESTED`, no bloquear la entrega verificable del otro.

## Matriz de decisiones

| Punto | Godot 4 | Unity 6.6 URP 2D | Verificar |
|---|---|---|---|
| Ruta base | PNG + JSON + `SpriteFrames.tres` | `.aseprite` nativo por `com.unity.2d.aseprite` 6.0.0; PNG fallback | Archivos de fuente, package, import |
| Animaciones | Tags → animaciones SpriteFrames; `default_loop` compartido | Tags → AnimationClips; Forward documentado en importador 5.x (6.0 por comprobar); loop/one-shot y timings a verificar | Idle/walk/attack clips y duración real |
| Pivotes y colisiones | slices JSON aparte + nodos creados por separado | slices no soportados en 5.x (6.0 por comprobar) → pivots/Physics2D verificados por separado | pies estables, hitbox no decorativa |
| Atlas | Packed sheet PNG + rects JSON | Importador genera Sprite/tiles o atlas del proyecto, no XML/.tres | Rects, padding, packing sin bleed |
| Tilemaps | TileSetAtlasSource + terrains y TileMapLayer | Tile Palette + Grid/Tilemap + RuleTile/Tilemap Extras | 3×3/5×5, esquinas, collider |
| Luces | `PointLight2D`, `CanvasTexture`, occlusion | URP 2D Renderer, `Light2D`, ShadowCaster2D, `_NormalMap`/`_MaskTex` | Estabilidad y legibilidad real |
| Pixel perfect | Godot texture filtering + viewport/camera | URP `PixelPerfectCamera`; filtro Point, PPU coherente | resolución 1x/escala, cámara en movimiento |

## Definición de acabado

`EDITOR_SOURCE_OK` implica Aseprite legible; `ART_APPROVED` implica revisión visual; `ENGINE_IMPORTED` implica que el Editor identificó recursos; `ENGINE_PLAYBACK_VERIFIED` implica escena reproduciendo poses/colisiones/look real; `RELEASE_READY` solo cuando todos los destinos solicitados tienen `ENGINE_PLAYBACK_VERIFIED` y la revisión artística está aprobada. Un JSON escrito por un agente representa **atestado** y requiere corroboración.

## Fallos prohibidos

- Instalar Pixel Perfect Built-in dentro de URP; confundir `UnityEngine.U2D` con `UnityEngine.Rendering.Universal`.
- Afirmar que Unity Importer usa `.tres` de Godot o que Godot interpreta `AnimationClip` de Unity.
- «Normal map = relieve exportado automáticamente por Malloy». Normal/mask deben generarse/autorarse y verificarse como archivos separados, con el mismo UV y rig.
- Usar `RuleTile` como equivalente automático a Godot terrains; definir conexión explícita por vecinos en cada motor.
