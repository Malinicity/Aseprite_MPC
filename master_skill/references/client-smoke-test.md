# Pruebas de aceptación en cada host (manuales, reproducibles)

**No sustituir por tests sintéticos.** Una aplicación se considera funcional solo cuando en ese host exacto se comprueba la conexión MCP, Aseprite y un preview visible por el modelo.

## Orden del smoke test

1. **Activar el skill:** invocarlo explícitamente (`$aseprite-master-skill` Codex, `@aseprite-master-skill` OpenCode, `/aseprite-master-skill` Hermes/Antigravity/Claude Code; en Claude Desktop seleccionar el skill en Customize). Pedir que cite una regla de `references/client-runtime-gates.md` con sus propias palabras, no una copia literal de su nombre.
2. **Conexión:** consultar tools de la instancia Malloy y llamar `health_check` en la misma app. Registrar versión, rutas sin secretos, `ok`, Aseprite encontrado y cantidad real de herramientas. Un resultado de otra app no cuenta.
3. **Autoría real:** en workspace dedicado crear `smoke/<host>-pixel-smoke.aseprite`, 32×32, dos capas, paleta de 4-6 colores, una forma asimétrica más una marca distintiva. Usar `draw_pixels` o `draw_pixel_map`; registrar `pixels_written` si aplica. Comprobar con `get_sprite_info` y `get_pixels` de la zona. NO publicar placeholder como entregable artístico.
4. **Imagen/visión:** obtener `render_preview(frame=1, views=["color","value","silhouette","actual"])`; pedir al agente describir la ubicación precisa de la marca asimétrica. Si el host sólo devuelve texto o el modelo adivina, marcar `VISUAL_QA_BLOCKED`; no suplir el test con `assess_sprite`.
5. **Loop:** crear dos frames realmente distintos y un tag, ejecutar `validate_loop` y comparar medidas/avisos. No declarar un walk real si sólo movió cels o copió frames.
6. **Exportar:** PNG con transparencia y `.aseprite` nativo en el workspace, sin `overwrite` no autorizado. Validar estructura e imágenes. Para Unity/Godot requerido, seguir el test propio del motor desde `references/engine-routing.md`.
7. **Negativos:** intentar con una ruta fuera del workspace y confirmar rechazo; intentar exportar sobre archivo existente y confirmar no-clobber. No ejecutar pruebas destructivas contra archivos valiosos.
8. **Registrar:** fecha, cliente/version, modelo, capacidad visión, salida `health_check`, archivos PNG y `.aseprite`, hashes SHA256, rutas, resultado por gate, resultados por motor y deuda.

## Resultados esperados por cliente

- **Codex Desktop:** skill listado bajo `$HOME/.agents/skills`; MCP en `config.toml`; pruebas con sesión nueva o recarga.
- **Claude Desktop:** ZIP cargado bajo Customize; local server en Extensions/Developer MCP disponible; si la cuenta o el modo chat no expone herramientas locales, no asumir que ya funciona.
- **Antigravity:** skill descubierto en `.agents/skills` o `~/.gemini/config/skills`; revisar MCP Servers y reiniciar/recargar.
- **OpenCode:** `opencode mcp list`; tool de skill muestra ID `aseprite-master-skill`; verificación de `mcp.servers.aseprite`.
- **Hermes:** skill en `~/.hermes/skills`, sesión nueva; consultar herramientas MCP y usar `/reload-mcp` tras cambiar config. Proyecto local puede exigir `hermes skills trust`.
- **Claude Code:** `/aseprite-master-skill` y `/mcp`; no confundir su configuración con Claude Desktop.

Si no se pueden ejecutar estas pruebas, el paquete podrá ser **ESTÁTICAMENTE VÁLIDO**, no **VALIDADO EN EL CLIENTE**.
