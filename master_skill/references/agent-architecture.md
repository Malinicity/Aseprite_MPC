# Arquitectura de agentes y diseño de skills | QA de ingeniería

## Routing sin tool hallucination

El skills `studio` de Pebbly usa sus propios `preflight`, `look`, `sprite_manage`, `validate`, `palette`, `draw grid` y agentes especializados, con puente Live WebSocket. El plugin de Willibrandon usa `pixel-mcp` y comandos `mcp__aseprite__...`. **Ninguna de esas firmas puede ser invocada en Malloy tal cual.** Traducir INTENCIONES a la tabla propia:

| Intención de otro sistema | Malloy comprobado | Precaución |
| --- | --- | --- |
| Pebbly `preflight` | `health_check` | No es conector Live |
| Pebbly `look preview` | `render_preview` | Ver `actual`, `value`, `silhouette` |
| Pebbly `look ascii` | `get_pixels(format="map")` | máximo 4096 px por llamada |
| Pebbly `look diff` | `diff_sprites` | Asegurar fuentes reales |
| Pebbly `draw grid` | `draw_pixel_map` | Leer contrato `rows`, `legend` |
| Pebbly `sprite_manage` | `create_sprite`, `save_sprite_as`, `resize_canvas`, etc. | Acciones separadas, no op genérico |
| Pebbly `palette ramp` | `generate_ramp`, `ramp_between`, `set_palette` | QA con `assess_sprite` |
| Pebbly `validate` | `validate_sprite_for_game_export`, `assess_sprite`, `validate_loop` | Tres visiones distintas |
| Pebbly `export` | `export_*`, `export_game_asset_bundle` | `overwrite=False` por defecto |
| Willibrandon `create_canvas` | `create_sprite` | Firmas no idénticas |
| Willibrandon `create_tag` | `add_tag` | Frames 1-based |
| Willibrandon `apply_auto_shading` | `shade_region_by_light`, `shift_along_ramp` | No son equivalentes pixel-a-pixel |
| Willibrandon `draw_with_dither` | `dither_band`, `fill_gradient` | Revisar patrón/paleta |

## Modelo de estados

`REQUESTED → PREFLIGHT_OK → BRIEF_LOCKED → PLAN_READY → SOURCE_STARTED → PIXELS_VERIFIED → ART_CRITIQUE → FIXED/REWORK → TECH_QA → EXPORTED → {GODOT_TESTED, UNITY_TESTED} (cada destino pedido) → DONE`.

Cualquier falla va a `BLOCKED_*` con evidencia. Nunca mutar a `DONE` por ausencia de errores. `SOURCE_STARTED` con scaffolds debe quedar `PLACEHOLDER_ONLY` hasta encontrar contenido original visualmente acabado.

## Roles lógicos

- **Art Director**: define style bible, visual focus, juego, prioridad de legibilidad y decide si un asset se produce.
- **Pixel Artist**: crea regiones/cels/frames y conserva layer hygiene.
- **Animator**: planea motion arcs y key poses, contact, timing.
- **Technical Artist**: diseñar atlas, pivotes, metadata, collision/lighting handoff.
- **Cold Critic**: read-only, recibe brief y renders, no autoriza cambios técnicos.
- **Release Engineer**: ejecuta validación, hashes, export/import gate, sin colorear art score.

Si no existe paralelismo real de agentes, ejecutar los roles secuencialmente con contextos separados y explicitar que el crítico NO es independiente.

## Idempotencia y control de cambios

Mantener nombres deterministas por `asset_id`, `revision`, `profile`, no overwrites por accidente. Trabajar en source versionada dentro de workspace, jamás modificar original sin snapshot; no guardar copias ilimitadas: una working copy y una referencia de aceptación; borrar temporales cuando no sean necesarios y lo permita el usuario. Cada batch valida forma, registra rango de píxeles/layers/frames, hace preview. Tras fallo, no reintentar automáticamente operación mutante sin inspeccionar estado.

## Gestión del contexto

SKILL.md principal debe ser compacto como router. Referencias cargadas por disciplina y archivo, no todas a la vez. No presentar el árbol de herramientas completo al modelo en cada llamada si la tarea sólo requiere cuatro APIs. En loops largos, usar manifest de progreso resumido, no repetir assets binarios. Preferir una llamada `render_preview` con varias vistas a cuatro llamadas redundantes.

## Evaluación y testabilidad

Las salidas de scripts y MCP tienen que ser estructuradas. Separar tests: (a) lint/crossrefs skill, (b) unit tests de validator local, (c) integración MCP real, (d) QA visual multimodal, (e) import y playback Godot, (f) import y playback Unity 6. No convertir el `PASS` (a) en evidencia de (c)-(e). Pin de commits y semántica de error para reducir deriva upstream.


## Delegación por motor

El agente de arte no necesita permisos de proyecto de código. El adaptador Godot y el adaptador Unity generan artefactos y verificaciones de forma separada con IDs/hashes comunes. Nunca intentar ejecutar `mcp__aseprite__...` heredado de otros plugins ni imaginar que `unity command` existe en una sesión sin CLI; inspeccionar capacidades disponibles. Si el usuario quiere ambos motores y no hay acceso a uno, el reporte de ese destino es `NOT_TESTED` y el otro conserva su estado real.
