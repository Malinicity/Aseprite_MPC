# Auditoría forense estática | Corte 2026-11-11

> **Nota de este fork (2026-12-18):** informe histórico sobre el commit fijado. El fork ya no incluye las plantillas de relleno, las herramientas de Minecraft, el asset spec, los generadores PGF (salvo sonido) ni tres comandos nativos; el inventario vigente está en `references/malloy-integration.md`.

> **Alcance y honestidad:** inventario completo de los árboles remotos vía API GitHub, lectura del código de ruta crítica y todos los SKILL.md relevantes; inspección de pruebas/CI, manifests, configuración, dependencias y riesgos. NO se ejecutaron las suites de los repos de terceros, ni Aseprite, ni Godot en este entorno. Inventariar 862 archivos NO equivale a leer línea por línea cada uno. Este informe es una auditoría estática **dirigida por riesgos y alcance funcional** con evidencias fijadas a commits, no una certificación de seguridad ni un pentest dinámico. No se encontraron pruebas de que todos los 165 comandos funcionen en la instalación concreta del usuario: `health_check` y pruebas de aceptación siguen obligatorios.

## Matriz de fuente fija

| Repo | Commit Git SHA (branch) | Árbol | Licencia | Cobertura concreta |
| --- | --- | ---: | --- | --- |
| [MalloyTheDev/aseprite-mcp](https://github.com/MalloyTheDev/aseprite-mcp) | `ebf1f2bc16d8a59211e03a7ed44b545699697270` (`main`) | 249 blobs | MIT, `pyproject.toml` | 165 encabezados de herramientas en `docs/TOOLS.md`, código completo de `src/aseprite_mcp/core/*.py` inspeccionado por catálogo estático, módulos `tools/*.py` por API/semántica, `app.py`, `server.py`, `pyproject`, seguridad, CLI, auditorías internas; se leyeron y catalogaron tests críticos (ver abajo) |
| [with-pebbly/aseprite-ai-artist](https://github.com/with-pebbly/aseprite-ai-artist) | `9def814c655acf86828f598ea88ca4cc41503389` (`main`) | 862 blobs | MIT | 14 `skills/*/SKILL.md`, agentes críticos, servidor/bridge/headless, TS tools, extensión Lua (puntos críticos), e2e/tests por inventario, ADRs y notas |
| [omer-metin/skills-for-antigravity](https://github.com/omer-metin/skills-for-antigravity) | `e8dcf4e8737921a10088bd5c9eb65e81f74c051f` (`main`) | 1.846 blobs | Apache-2.0 | `skills/pixel-art-sprites/` íntegro (4 .md); adicionalmente `skills/pixel-art/` íntegro (4 .md) por perfil SNES/HD2D. 1.838+ files del repo son otros skills no pertinentes, excluidos del alcance. |
| [willibrandon/pixel-plugin](https://github.com/willibrandon/pixel-plugin) | `dee350645b705916655c013f208bf5580ecb9317` (`main`) | 47 blobs | MIT | Todos los cuatro `skills/*/SKILL.md`, referencias y ejemplos por inventario; `CLAUDE.md`, configuración, scripts/command index, checklist de pruebas, problemas conocidos, binario detectado sin ejecutar |
| [saint11/Saint11Tutorials](https://github.com/saint11/Saint11Tutorials) | `ce1393eb2c46441d917134a9fd52e15575ee10a7` (`master`) | 174 | CC BY 4.0 en README | Repositorio educativo complementario, inventario de GIFs de top-down, vegetación, animación, técnicas de pixel art; no redistribuido |
| [SalvaPixel/PixelLight](https://github.com/SalvaPixel/PixelLight) | `c67f7b470c1cf93999b85c16387b3ca801d4c10e` (`main`) | 95 | MIT | `README.md`, `shaders/light.gdshader`, `docs/decisions.md`, `docs/mistakes.md`, `docs/benchmarks.md`, scripts GDScript por inventario |
| [azagaya/laigter](https://github.com/azagaya/laigter) | `8e14e60b210e279b0cadae9a0cdad9a8cdba693b` (`master` según árbol observado) | 259 | GPL-3.0 | Inventario y licencia; software opcional de creación de normales. NO se integra su fuente GPL. |

## 1. Malloy: implementación real y semántica

### Arquitectura inspeccionada

- `src/aseprite_mcp/server.py`: importa módulos de herramientas y registra aplicación MCP; `app.py`: `StrictMCPServer` aplica normalización JSON Schema (`portable_schema`) y MCP tool annotations. Las anotaciones sugieren efectos pero **no proporcionan aislamiento de permisos**.
- `core/config.py`, `paths.py`: workspace, resolución canónica, rechazo de rutas absolutas/`..`, nombres Windows reservados, symlink/junction; permite opt-out explícito `ASEPRITE_MCP_ALLOW_ABSOLUTE=1`, prohibido por este skill. **Los hardlinks preexistentes y los archivos maliciosos dentro del workspace** no son una garantía de seguridad por estar contenidos en una ruta.
- `core/runner.py` invoca procesos Aseprite usando argumento-lista sin shell; control de tiempo, bounded capture, limpieza de scripts Lua; no es sandbox de procesos ni análisis antivirus del ejecutable.
- `core/luagen.py`: serialización y generación Lua a partir de argumentos escapados; revisado junto a `core/oplib.py` y `core/models.py` sobre normalización de parámetros. Herramientas batch usan lista de ops validada, y `dry_run` valida FORMA sin abrir Aseprite.
- `core/limits.py`: caps operativos. Ejemplos: `MAX_BATCH_OPERATIONS=500`, `MAX_PIXEL_LIST_LENGTH=65536`, `MAX_READ_REGION_PIXELS=4096`, `MAX_ASSESS_PIXELS=1048576`, `MAX_FRAMES_PER_DIRECTION=32`, `MAX_GRID_CELLS=1024`.
- `core/quality.py`, `craft.py`, `figure.py`, `ramplint.py`, `spritediff.py`, `loopcheck.py`: métricas de pixel art, errores de rampas, forma, soporte, diferencias y loops. Son útiles, **no son un director de arte automático**.
- `core/engines/godot.py` + `tools/export_presets.py`: genera `.tres` `SpriteFrames` con `AtlasTexture` por frame, tiempos derivados de metadatos JSON array de Aseprite, tags y `default_loop`; no genera pivotes, hitboxes, 9-slice, lógica de TileSet, navegación ni 3D. `export_slice_metadata` exporta pivot/collision/hurtbox/attach datos por JSON para integración posterior.
- `tools/workflow.py`: `create_character_sprite`, `create_tileset_project`, `make_8_direction_walk_template`, `scaffold_cycle` son **scaffolding determinista** (no IA generativa). `make_4_frame_idle_animation` desplaza cels, no anima articulaciones nuevas. `export_game_asset_bundle` se niega con defectos medidos salvo waiver; los `observations` no son fallos automáticos.
- `tools/inspect.py`: `render_preview` soporta vistas `color`, `value`, `silhouette`, `actual`; `get_pixels` lee en regiones; `assess_sprite` mide paleta, silueta, ruido, bordes, color, tiling opcional y soporte de figura. Puede aprobar un sprite mediocre.
- `tools/animation.py`: `validate_loop` devuelve `workflow_manifest.v1` con `validation.passed` y warnings; medir spacing, cels vacíos, foot contact, frames adyacentes repetidos y tiempos no garantiza actuación convincente.
- `tools/tilemap.py`: crea ediciones reales en capas tilemap Aseprite 1.3, índices de tiles y grilla. No crea RuleTiles/AtlasSource de Godot ni colisiones/navegación.

### Hallazgos registrados

| ID | Severidad | Hallazgo | Evidencia directa | Mitigación del skill |
| --- | --- | --- | --- | --- |
| M-01 | HIGH arte | Scaffolds parecen completos por manifest | `tools/workflow.py` docstring explicita deterministic/no AI; `make_8_direction_walk_template` frames placeholders | Gate contenido original, prueba de diversidad de frames y crítica independiente |
| M-02 | HIGH integración | `SpriteFrames.tres` sin pivotes/hitboxes/9-slice | `tools/export_presets.py::export_godot_spriteframes`, `core/engines/godot.py` | Export slice JSON + integración Godot aparte, layout/timing test |
| M-03 | HIGH seguridad | Editar file existente escribe in-place | `app.py` INSTRUCTIONS y herramientas de dibujo | Working copy obligatorio, workspace separado, no `overwrite` por defecto |
| M-04 | MED seguridad | Sandbox de paths NO equivale a sandbox de Aseprite ni trust del workspace | `SECURITY.md` secciones threat model/out of scope, `core/config.py` | No fuentes no confiables, no `ALLOW_ABSOLUTE`, trabajo separado |
| M-05 | MED semántica | `ok` no significa gate pasado | `validate_sprite_for_game_export` documenta `validation.passed`; `export_game_asset_bundle` distingue defects y observations | Leer nested verdict, no afirmar PASS por `ok:true` |
| M-06 | MED CI/docs | Texto del repo cita 156 herramientas, `docs/TOOLS.md` enumera **165** | README y herramienta `tests/test_tool_docs.py` | Mostrar versión y registrar conteo dinámico `health_check`; listar 165, no fijar capacidades a marketing |
| M-07 | MED ejecución | API headless de Aseprite puede crashear/no-op para comandos de UI | `docs/HEADLESS.md`, pruebas y ejemplos | Usar wrappers existentes, nunca improvisar `app.command.PlayAnimation`, `Ink.SHADING`, scripting sin pruebas |
| M-08 | MED rendimiento | Presupuestos de imagen, batch, frame y salida pueden limitar trabajos grandes | `core/limits.py`, `runner.py` | Dividir por asset/región, revisión de pixeles reales, limitar tools calls |
| M-09 | LOW art | Métricas “limpias” no predicen belleza | comentario `app.py`, `workflow.py`, `inspect.py` | Crítica visual fría antes de export |

### Evidencias de pruebas (existencia, no ejecución propia)

- `tests/test_tool_docs.py`: 11 tests declarados para concordancia de registry/README/docs; cuenta de headers observada: **165 únicos**.
- `tests/test_engine_godot.py`: 12 casos declarados sobre formato `.tres`, tags, duraciones y escapes.
- `tests/test_path_sandbox.py`: 40 casos declarados (nombres Windows, junctions, symlinks, workspace).
- `tests/test_hardening.py`: 84 casos declarados (límites, timeouts, bloat, clobber, output bounded).
- `tests/test_bundle_gate.py`: 10 casos declarados sobre refusals, defects, waiver.
- `tests/test_workflows.py`: 8 tests declarados, uno por workflow base.
- `tests/test_walk_template_batch.py`: 3 casos declarados sobre consistencia y eficiencia del scaffold.
- `tests/test_result_shape.py`: 7 tests declarados sobre verdicts.
- CI público en último head de Malloy: CodeQL `success`; CI visible `success` del commit anterior. **No se debe presentar esto como ejecución propia ni como validación definitiva en la máquina del usuario.**

## 2. Pebbly Aseprite AI Artist

- **14 skills** `studio`, `brief`, `concept`, `new`, `draw`, `shade`, `rig`, `animate`, `palette`, `tileset`, `review`, `fix`, `export`, `submit`; se examinaron todos los `SKILL.md` y sus rutas.
- `src/server.ts`, `src/tools/*.ts`, `src/bridge/{bridge,headless,client,selector}.ts`, `extension/ai-artist.lua` inspeccionados en ruta de mando. Live bridge WebSocket local 127.0.0.1, protocolo propio, y modo headless; nada de ello es un comando Malloy. `preflight`, `look`, `sprite_manage`, `grid`, `recolor`, `validate` no se pueden invocar por nombre con Malloy.
- Técnicas adoptadas y reescritas: brief compacto, concepto antes del dibujo, capas por estructura, observación después de cada pase, crítica fría independiente (`agents/pixel-critic.md`), A/B con snapshot, correcciones localizadas, máximo de 3 iteraciones, tiles 3×3.
- **Riesgo de proceso:** el score 7/10 de un crítico LLM no constituye un criterio calibrado; el nuevo skill usa BLOCKER/MAJOR/MINOR y verificación contextual como primera autoridad.
- `src/bridge/bridge.ts` documenta un socket localhost y límite de payload: no trasladarlo al setup Malloy por error. `skills/submit` depende de publicación en galería externa: excluido por no corresponder al trabajo del usuario.

## 3. Omer Metin: dos skills relacionados

- `skills/pixel-art-sprites/{SKILL.md,references/patterns.md,references/sharp_edges.md,references/validations.md}` (4 archivos). Guías para siluetas, caminata, tiles, paletas, escala de pixeles; validaciones principalmente heurísticas/regex de motores (no tests de imágenes ni Aseprite).
- `skills/pixel-art/{SKILL.md,references/patterns.md,references/sharp_edges.md,references/validations.md}` (4 archivos adicionales) se revisó porque expande SNES, selout, hue shifting, HD-2D, jitter y subpixel.
- **Riesgo técnico:** ejemplos son recetas y pseudocódigo (mucho JavaScript), NO herramientas ejecutables. Hay un `description` del frontmatter de pixel-art-sprites que concatena `designUse` por error tipográfico; no copiar headers literalmente. Explicaciones retro simplificadas se contrastaron con documentación real de SNES, no usar “32 colores = hardware SNES”.

## 4. Willibrandon Pixel Plugin

- Cuatro SKILL.md: `pixel-art-creator`, `pixel-art-animator`, `pixel-art-professional`, `pixel-art-exporter`; inspeccionados junto con guía de integración, `CLAUDE.md`, config, scripts, `docs/KNOWN_ISSUES.md` y `docs/TESTING_CHECKLIST.md`.
- Usa `pixel-mcp` propio, nombres de herramientas diferentes (`create_canvas`, `create_tag`, `apply_auto_shading`, `draw_with_dither`), ejemplos pensados para Claude Code, no se transfieren como APIs.
- **Defecto documentado** en checklist: sombreado de modo indexado invirtió colores en `pixel-mcp` v0.5.0 (test de árbol sombreado). El nuevo skill pide preview y QA material/color antes de aprobar un indexed shade pass. Esto no demuestra que Malloy tenga el mismo bug.
- El repo contiene binario `.exe` en el árbol: no descargar ni ejecutar por investigación. Técnicas adoptadas: color modes, timing, linked cels, export formats, dithering, index conversion, fallbacks de Windows.

## 5. Investigación adicional SNES-HD / Eastward

- **Fuentes primarias Eastward:** [GameDeveloper 2021](https://www.gamedeveloper.com/art/eastward-s-creators-share-insights-on-making-pixel-art-adventures), [GameDeveloper IGF 2020](https://www.gamedeveloper.com/business/road-to-the-igf-pixpil-s-i-eastward-i-), [Eastward oficial](https://eastwardgame.com/media/). Confirman Aseprite, separación de techos/paredes, custom 3D/2D engine, normal/bump pintado, luces, niebla, rayos, diseño hecho a mano.
- **Repos de técnica:** Saint11 (CC BY 4.0) para top-down/tiles/material/animación; PixelLight Godot 4 (MIT) para cuantización de luz, dithering de rampas y shadow DDA; Laigter GPL-3.0 sólo como herramienta opcional externa.
- **Documentación primaria:** [Aseprite CLI](https://aseprite.org/docs/cli), [Aseprite Lua API](https://aseprite.org/api/), [Sprite Sheets](https://aseprite.com/docs/sprite-sheet/), [Godot luces 2D](https://docs.godotengine.org/en/stable/tutorials/2d/2d_lights_and_shadows.html).

## 6. Matriz de riesgo residual y cierre

| Validación | Estado en esta auditoría | Criterio para cerrar |
| --- | --- | --- |
| Descubrimiento completo de herramientas | **PASS estático**: 165 headers; módulos inspeccionados | `health_check.tools_registered` en entorno real |
| Integración Malloy en Windows | **NOT EXECUTED** | prueba sprite real + PNG export ida/vuelta |
| Asset orgánico HD completo | **NOT EXECUTED** | personaje original 4 direcciones + animación y crítica visual |
| Aseprite indexed/alpha | **STATIC ONLY** | tests de cuantización y fuente real |
| Export Godot .tres | **STATIC + tests upstream observados** | importar y reproducir tags en Godot instalado |
| Arte cinematográfico iluminado | **DESIGN ONLY** | bioma real, test de escena, captura/sombras sin flicker |
| Seguridad de dependencias | **STATIC PATH/CODE REVIEW** | análisis dinámico de paquete instalado y cadena de suministro |

**Resultado final de la revisión:** no hay bloqueos de diseño para crear un master skill seguro y operativamente útil. La aprobación como "pipeline de producción certificado" depende aún de las pruebas externas anteriores. No vender las pruebas del skill local como pruebas del software tercero.
