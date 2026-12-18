# Aseprite / CLI / Lua: operaciones seguras y diagnóstico

Aseprite permite scripting con Lua y CLI `--batch` para abrir, procesar, exportar spritesheets JSON. El pipeline Malloy abstrae esto en wrappers comprobables. Fuentes primarias: https://aseprite.org/docs/cli , https://aseprite.org/api/ , https://aseprite.com/docs/sprite-sheet/ .

## Problemas típicos

**`health_check` no encuentra Aseprite**: `ASEPRITE_PATH` debe señalar el `.exe` real (Steam o standalone) y proceso con permisos normales. Nunca asumir `C:/Program Files/Aseprite/Aseprite.exe` es universal.

**MCP crea archivos en otra carpeta**: inspeccionar workspace `health_check`; si no se configuró, puede usar `%LOCALAPPDATA%` por defecto. Siempre poner `ASEPRITE_MCP_WORKSPACE` explícito.

**Prohibición de ruta absoluta**: esto es protección, pasar nombres relativos al workspace. No activar `ASEPRITE_MCP_ALLOW_ABSOLUTE` para evitar refactor de rutas.

**Frame equivocado**: Malloy usa frames 1-based, mientras que algunos CLI `--frame-range` usan 0-based, el wrapper se encarga; nunca mezclar índices.

**Dibujo no visible**: chequear layer/frames reales, op `pixels_written`, `pixels_clipped`, selección activa (`get_selection`), opacidad/cel; comparar `get_pixels` y `render_preview`.

**Batch dice ok pero no dibuja**: `dry_run` es preflight estático; repasar `apply_operations(... dry_run=False)` y salida. Una op no permitida por `oplib` se rechaza, no se admite la totalidad de las 166 funciones dentro de batch.

**Gradiente/mirror UI no funciona**: `docs/HEADLESS.md` de Malloy demuestra que varias operaciones de UI de Aseprite fallan/crashean o devuelven no-op cuando se invocan bajo `-b`. Usar herramientas específicas de Malloy, como `fill_gradient`, `shade_region_by_light`, `draw_symmetric_pixels` que implementan lógica propia; no inventar Lua `app.command.PlayAnimation` como prueba.

**Index color corruption**: realizar copia y preview de cada paso antes/después de `set_color_mode`/`quantize_palette`; en indexed cada píxel referencia índice, no RGB. Evitar remap de paleta que cambie tonos sin una tabla de correspondencia comprobada.

**Spritesheet troceado / jitter al animar**: revisar padding, trim, pivot/foot anchor y regiones atlas. `export_godot_spriteframes` no gestiona todo este sistema. Testear imports en Godot.

**Windows long path / dispositivo reservado**: rutas limpias ASCII/Unicode en workspace del usuario, sin device names ni ADS. Herramientas de Malloy v0.10 tienen guardas, pero una ruta mal escogida sigue siendo un problema operativo.

## Checklist antes de escalar un bug

`health_check`, versión Aseprite, versión/commit Malloy, workspace, nombre de herramienta y parámetros sanitizados, manifest completo, previews y diferencia a partir de un sprite mínimo. No compartir un proyecto privado ni paths sensibles en reportes públicos.
