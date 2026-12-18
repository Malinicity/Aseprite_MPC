---
name: aseprite-master-skill
description: "Produce y audita pixel art original en Aseprite con Malloy MCP: SNES-HD, estilo cinematográfico, animación, tiles y biomas para Godot 4 o Unity 6."
---

# Aseprite_MasterSkill v4.0 | universal agent skill

**Objetivo:** dirigir la producción y QA de pixel art original con Aseprite + `MalloyTheDev/aseprite-mcp`, preservando un solo flujo artístico y dos exportadores independientes (`godot4`, `unity6`). **No sustituye el servidor MCP, el editor ni la competencia visual del modelo.** Funciona con clientes que cargan Agent Skills y acceden al MCP; para otros, usar el adaptador de instrucciones genéricas. No prometer compatibilidad universal sin probar el cliente.

## Descubrimiento del entorno (OBLIGATORIO, antes de modificar un asset)

1. **Identificar cliente** (`codex`, `claude-desktop`, `claude-code`, `antigravity`, `opencode`, `hermes` o `generic`) y método real de carga. Consultar `references/client-compatibility.md` y `references/client-runtime-gates.md`. El skill instalado NO implica MCP conectado; el MCP conectado NO implica acceso visual.
2. **Descubrir herramientas MCP en vivo** (lista y schemas), no asumir que sus nombres estén expuestos sin prefijos por el cliente. Comprobar `health_check`, versión Aseprite, `ASEPRITE_MCP_WORKSPACE` y lectura de `render_preview` como imagen. Exigir `get_sprite_info` y herramientas de dibujo por nombre de catálogo en `references/malloy-integration.md`.
3. **Capacidades, no marcas.** Clasificar: acceso a tools; capacidad de inspeccionar previews realmente; acceso a archivos del workspace; scripts locales; acceso a proyecto Godot/Unity. Si falta imagen visible para el agente, marcar `VISUAL_QA_BLOCKED` y no aprobar estéticamente. Si falta MCP, `BLOCKED_MCP` y NO inventar dibujos.
4. **Seguridad:** servidor MCP en stdio local; workspace dedicado explícito; `ASEPRITE_MCP_ALLOW_ABSOLUTE` ausente o falso; no ejecutar comandos arbitrarios ni modificar configs del host sin autorización. Claude Desktop por ZIP es distinto de Claude Code por directorio. Ver `references/client-security.md`.
5. **El modelo local también debe ser competente.** MCP da acciones, no criterio visual ni consistencia semántica por sí solo. Los modelos de texto sin visión no pueden firmar la revisión artística. `references/local-models-and-portability.md`.

## Activación progresiva

**Para cada trabajo:** leer `references/production-workflow.md`, `references/art-direction.md`, `references/quality-gates.md`, `references/engine-routing.md`. Cargar solo las demás referencias necesarias:

| Necesidad | Lectura obligatoria |
| --- | --- |
| Aseprite/Malloy y comandos | `references/malloy-integration.md`, `references/aseprite-troubleshooting.md` |
| SNES-HD auténtico o moderno | `references/snes-hd-style.md` |
| Elegir y medir el estilo (SNES clásico, SNES premium, HD-2D) | `references/style-profiles.md` |
| Generadores PGF (vistas, clips, mundos) y sus límites | `references/pgf-workflow.md` |
| Nivel de calidad objetivo (chibi, monstruos, escenas RPG) y brecha actual | `references/visual-targets.md` |
| Crear personajes RPG (razas, géneros, clases, proporciones) y monstruos | `references/characters.md` |
| Dibujar cualquier sprite: piezas a píxel (20–96 px) o SVG reducido (más grande) | `references/vector-pixel-art.md` |
| Escenas cenitales, autotile de 47 tiles, props y paneles de UI en paleta cerrada | `references/scene-tiles-ui.md` |
| Cinemático, inspiración técnica Eastward | `references/eastward-cinematic-style.md` |
| Personajes, criaturas, idle, walk, attack | `references/character-animation.md` |
| Tiles, terreno, biomas, oclusión | `references/tiles-biomes.md`, `references/portfolio-consistency.md` |
| Godot | `references/godot-export.md` |
| Unity | `references/unity-6-export.md`, y luz/tiles según tarea |
| Ambos motores | `references/cross-engine-parity.md` |
| Revisión/art review | `references/quality-gates.md`, `references/agent-architecture.md` |
| Configuración específica de host | `references/client-mcp-configuration.md`, `references/client-compatibility.md`, `references/client-smoke-test.md` |
| Derechos/licencias/canon | `references/source-provenance.md` |

## Principios inviolables

- **Un placeholder no es arte.** `create_character_sprite`, `create_tileset_project`, `make_8_direction_walk_template`, `scaffold_cycle` y `build_asset_from_spec` pueden crear estructura determinista. El agente DEBE pintar contenido deliberado, comprobar `pixels_written`, revisar los frames y presentar evidencia visual.
- **No inventar herramientas ajenas.** Los comandos `look`, `preflight` y `sprite_manage` de Pebbly y `mcp__aseprite__*` de Pixel Plugin no equivalen a Malloy. Leer `tools/list` antes de usar firmas y argumentos.
- **Escala 1x manda.** Revisar silueta, lectura de valores, clusters, separación de materiales y contraste con bioma en tamaño real. Previews 8x revelan errores de cluster; no validan legibilidad a 1x.
- **Originalidad.** Estilos SNES-HD y Eastward son objetivos técnicos de arte, no permiso para copiar assets, diseños, composiciones o personajes de otras obras.
- **No mezclar estados de prueba.** `TECHNICAL_PASS` ≠ `ART_APPROVED` ≠ `GODOT_VERIFIED` ≠ `UNITY_VERIFIED` ≠ `CLIENT_RUNTIME_VERIFIED`. Una bandera en JSON es declaración del agente, nunca prueba directa de editor.
- **Atomicidad práctica.** Crear en workspace, snapshot antes de editar arte existente, comparar después. No modificar repos de juego, sobrescribir arte ajeno ni borrar originales sin instrucción expresa. `apply_operations(dry_run=True)` solo valida forma de operaciones, no runtime.
- **No autotitulación de excelencia.** Medidas de Malloy y tests de scripts verifican propiedades técnicas, no belleza. Crítica visual independiente cuando esté disponible; `self_review_only` explícito cuando no.
- **Paridad sin suposiciones (`both`).** Un `.aseprite` produce assets para uno o ambos motores, pero sólo se marca VERIFIED por motor con evidencia desde ese editor/runtime. Evaluar `validate_loop` por animación y el gate `mcp_readback_ok` en cualquier motor. El exportador de Malloy a Godot no crea colisiones ni escenas; el importador Unity no resuelve todo el metadato de slices.

## Plan de producción

Ejecutar P0-P8 de `references/production-workflow.md`: **preflight → brief/style bible → concepto y silueta → pintura/materiales → preview/QA → animación/tiles → crítica y corrección A/B → exportación por engine → reporte.** La ruta mínima para una corrección puntual está documentada ahí. Usar `templates/art-brief.json`, `templates/style-bible.json`, `templates/asset-manifest.json`, `templates/review-report.json` y `templates/client-capability-report.json`.

## Entrega y evidencia obligatoria

Informar (a) host/versión/cliente, (b) herramientas disponibles y `health_check`, (c) rutas/hashes de archivos fuente, (d) imágenes de control visibles a 1x, (e) crítica con observaciones localizadas, (f) exportaciones y metadatos, (g) estados separados para cada motor y (h) limitaciones exactas. No afirmar integración probada si solo se creó una configuración o ejecutó un validador offline. `scripts/check_client_capabilities.py` sólo inspecciona **declaraciones** del host y no sustituye MCP real; `scripts/validate_assets.py` también es estático.

## Instalación multicliente

La instalación y las rutas están en `README.md` y `references/client-compatibility.md`. `install.ps1` copia **solo el skill** a directorios nativos, sin tocar archivos MCP. `scripts/generate_mcp_configs.py` genera **fragmentos para revisar y fusionar**, sin modificar configuraciones existentes. Claude Desktop requiere ZIP + MCP separado, no usa la carpeta `.agents/skills` como ruta de carga. Local modelos sin soporte de skills: `clients/generic/AGENT_INSTRUCTIONS.md`. Nunca confundir `Claude Desktop` con `Claude Code` ni `Codex Desktop` con ChatGPT remoto.
