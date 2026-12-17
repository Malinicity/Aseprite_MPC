# Unity 6.6 (6000.6) | adaptador Aseprite y contrato de importación

## Evidencia de versión y propósito

A 2026-11-11: `6000.6.8f1` es la última versión estable de Unity 6.6 identificada en release oficial (2026-11-03); `6000.7` es beta, `6000.3` es LTS. El importador `com.unity.2d.aseprite` se documenta como **6.0.0 para 6000.6**. Unity 6.3 LTS no usa necesariamente ese package major. **Nunca fijar el paquete a 6.0 en otro Editor sin consultar Package Manager y `packages-lock.json`.** Una matriz de compatibilidad independiente está en `unity-research-audit.md`.

Fuentes: https://unity.com/releases/editor/whats-new/6000.6.8f1 ; https://docs.unity.com/en-us/engine/6000.6/manual/packages-list/packages-all/pack-safe/com-unity-2d-aseprite ; https://unity.com/releases/unity-6/support

## Preflight (sin suposiciones)

1. Inspeccionar `ProjectSettings/ProjectVersion.txt`. Si falta un proyecto, **no inventar** detalles de una instalación de Unity. `scripts/audit_unity_project.py` es un preflight estático de solo lectura.
2. Confirmar que el proyecto use **Universal 2D/URP y 2D Renderer**, no asumir por llamarse «2D». En Unity, inspeccionar Graphics Settings/Quality Settings y Renderer Data real. Para Built-in, el adaptador de iluminación URP **no aplica**.
3. Inspeccionar paquetes instalados en Package Manager o en `Packages/packages-lock.json`: `com.unity.2d.aseprite`, `com.unity.render-pipelines.universal` (URP), `com.unity.2d.tilemap.extras` si hay RuleTiles y `com.unity.2d.animation` solo si se necesita rig 2D. No instalar o cambiar paquetes sin autorización. No instalar por separado `com.unity.2d.pixel-perfect` en URP.
4. Elegir `import_mode` antes de pintar: `Animated Sprite` para personajes, `Tile Set` para tilemaps nativos, `Sprite Sheet` si se desea cortar manualmente. Los nombres de opciones y su disponibilidad se deben confirmar en la versión efectiva del importador.
5. Elegir un `pixels_per_unit` único para el juego, por ejemplo 16 o 32 si un tile de 16/32 px ocupa 1 unidad. **NO** aceptar ciegamente default 100 PPU de importadores antiguos. Un cambio posterior afecta escalas, pivotes, colliders y cámaras.

## Ruta A: importación `.aseprite` directa (preferida)

1. Producir y guardar `.aseprite` original en el workspace Malloy; registrar SHA-256, layers, nombre de tags y timing con `get_sprite_info`; actualizar manifest.
2. Copiar/importar con acción autorizada el source en `Assets/Art/<biome>/<asset_id>/<asset_id>.aseprite` del proyecto Unity. Esta copia versionada es la fuente bajo control de versiones en Unity; si se mantiene otra fuente externa, documentar política de sincronización, nunca 2 fuentes mutables sin contrato.
3. Abrir importador Aseprite en Unity: elegir import mode, PPU, opciones de layer visibility, Filter Point, sin compresión con pérdida y sin mipmaps para pixel art según ruta técnica. Generar sprite(s), AnimationClip(s) y prefab si están soportados y habilitados. Leer las versiones y opciones reales en el Inspector.
4. **Contrato de animación**: tags en Aseprite `idle_s/walk_s/attack_s`, dirección Forward como objetivo conservador (límite de 5.x, confirmar 6.0), duración explícita, distinguir loops (idle/walk) y one-shots (attack/hurt/death), revisar que el importador preserve el comportamiento. En documentación 5.x, directions inversas/ping-pong no son compatibles; **verificar si 6.0 ha cambiado** antes de afirmar lo contrario. No depender de tags omitidos.
5. **Contrato de pivotes/hitboxes:** la documentación pública del importador 5.x declara slices no soportados; no asumir soporte adicional en 6.0 sin inspección real. Usar `export_slice_metadata` como intercambio externo documentado, configurar pivotes en Sprite Editor y colliders en Unity. Para rig multilayer, revisar SortingGroup, jerarquía y orden de partes. La importación de `AnimationClip` por sí sola no crea state machines ni lógica de juego.
6. **Verificar**: `AssetDatabase` (subassets `Sprite`, `AnimationClip`, opcional prefab) y un AnimationController o escena de prueba. Comparar poses, widths, PPU, pivots, tag naming, alpha, sorting y timing. Archivo en `examples/unity/Editor/AsepriteMasterImportAudit.cs` produce un reporte leído por `scripts/validate_assets.py` cuando se incluye en el manifest v2. No se ha ejecutado ese archivo dentro de Unity en este entorno. Copiar el JSON que escriba en `<UnityProject>/AsepriteMasterQA/` al workspace de validación y enlazar su ruta relativa en `engines.unity6.import_audit_report`; el archivo no es una prueba de reproducción.

## Ruta B: PNG/JSON fallback (cuando la importación directa no resuelve el caso)

`export_spritesheet` + `export_frames` y metadata JSON de Malloy. Configurar `Texture Type=Sprite`, `Sprite Mode=Multiple`, `Filter=Point`, sin compresión con pérdida, `Mip Maps=Off`; recortar sprites por rects (`Sprite Editor` o `ISpriteEditorDataProvider`) sin editar YAML `.meta` manualmente; asociar tags→AnimationClips y timings→duraciones mediante código Editor validado para esa versión. **No** afirmar que Unity crea AnimationClips automáticamente desde un PNG/JSON genérico. Regenerar con pipeline reproducible, no con transformaciones destructivas no documentadas.

## Atlas, UI, colisiones, tiles

- **SpriteAtlas V2**: atlas separado del `.aseprite` authoring. Usar configuración y packing de Unity solo cuando haya necesidad real de batching/plataforma; no packing prematuro si perjudica la trazabilidad de sprites.
- **Sprites secundarios**: normal y mask maps tienen mismas dimensiones/UV que el art original, `_NormalMap`/`_MaskTex` en Sprite Editor, revisar `Sprite-Lit-Default`. Ver `unity-pixel-lighting.md`.
- **Tile Set import:** el importador 5.x reconoce tilemaps y genera Tiles/Tile Palette con import mode específico, pero mezcla de tile sizes puede truncar comportamiento; verificar en 6.0. `RuleTile` y Tilemap Collider 2D no se generan porque exista el sprite; se configuran con las reglas específicas del motor.
- **Asset validation:** `scripts/audit_unity_project.py` (PackageManager/Editor/Assets), auditoría opcional de Editor, QA visual a escala 1x y con cámara en movimiento, playback real con logs y screenshots. Cualquier ruta sin Editor ejecutado queda `UNITY_NOT_VERIFIED`.

## Fallos y remedios por prioridad

| Síntoma | Verificación | Acción |
|---|---|---|
| `.aseprite` aparece como archivo no procesado | Package Manager, Console, importer | Activar Aseprite Importer compatible; ver error de asset |
| Sprites demasiado pequeños/grandes | Sprite.pixelsPerUnit vs style-bible tile px | Estandarizar PPU en importer y mundo |
| Un tag no produjo clip | `AssetDatabase.LoadAllAssetsAtPath` y tags exactos | Revisar Forward, loop y opciones Animation Clips |
| Se perdieron pivotes/slices | En 5.x slices no soportados; inspeccionar 6.0 | Ruta metadata y Sprite Editor/Collider2D aparte |
| Vegetación sin oclusión | sorting layers, pivote, ShadowCaster2D | Separar copa/tronco y configurar orden/casters |
| Luz borra la paleta | Shader/material, render scale/URP | Limitar light styles, paleta/fx y revisitar lookdev |
| Borde borroso o tiles con bleeding | Compression, filter, mipmaps, pivotes, atlas padding | Point/no mipmap, apilar tiles y test cámara |

## Estado de verificación

Antes de marcar `UNITY_VERIFIED` registrar proyecto, editor real, package version efectivo, GUID/ruta asset, sprites/clips detectados, scene test, screenshot 1x y semántica loop/one-shot. Un JSON con `status=PASS` generado fuera de Unity NO prueba que Unity importó nada.
