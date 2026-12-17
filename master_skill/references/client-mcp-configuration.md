# Configuración MCP por cliente (stdio local)

**Principio:** configurar **una sola instancia lógica** Malloy por cliente, no mezclar con Pebbly ni Pixel Plugin. Con 165 herramientas la superficie es grande; limitar las herramientas del agente cuando el host lo soporte sin esconder las indispensables para el pipeline. Usar `uv --directory <CHECKOUT_MALLOY> run aseprite-mcp` para un checkout local inspeccionado, o adoptar `uvx` con una revisión fija conocida según docs de Malloy.

## Generar fragmentos compatibles sin modificar settings existentes

```powershell
python .\scripts\generate_mcp_configs.py --checkout 'C:\Tools\aseprite-mcp' --aseprite-exe 'C:\Program Files\Aseprite\Aseprite.exe' --workspace 'C:\Art\AsepriteWorkspace' --output 'C:\Art\mcp-snippets'
```

Los cinco archivos resultantes son ejemplos **para fusionar manualmente**; no sustituir configs JSON/TOML/YAML existentes: hacerlo borraría otros MCP. Se admiten rutas con espacios en Windows porque los argumentos son listas, no cadenas para una shell. El script rechaza `--output` no vacío y rutas no absolutas, y no ejecuta Aseprite ni uv.

| Cliente | Archivo de referencia generado | Config real |
| --- | --- | --- |
| Claude Desktop | `claude-desktop.mcp.json` (`mcpServers`) | Config MCP de Claude Desktop desde Settings/Developer; usar «Edit Config» o Extension Manager según versión |
| Codex | `codex.mcp.toml` (`mcp_servers`) | `~/.codex/config.toml` (mezclar tabla) |
| Antigravity | `antigravity.mcp.json` (`mcpServers`) | `~/.gemini/config/mcp_config.json` |
| OpenCode | `opencode.mcp.json` (`mcp.servers`) | `opencode.json(c)` o config global de OpenCode |
| Hermes | `hermes.mcp.yaml` (`mcp_servers`) | `~/.hermes/config.yaml` |

**Claude Code:** configurar MCP desde las herramientas MCP de Claude Code, no suponiendo que Claude Desktop y Claude Code comparten el mismo archivo. **Hermes en WSL:** las rutas deben existir *dentro del entorno Linux* donde se inicia el servidor MCP y Aseprite debe ser ejecutable allí; no pegar rutas Windows a un host Linux sin puente probado.

## Preflight manual

1. Revisar qué binario `uv` se usa y que el checkout tenga `pyproject.toml` de Malloy.
2. Habilitar en **el cliente exacto** las herramientas de MCP y comprobar `health_check`.
3. Confirmar que `ASEPRITE_MCP_ALLOW_ABSOLUTE` no está habilitado y el workspace es dedicado.
4. Crear un sprite desechable, dibujar un patrón no trivial, leer contadores, abrir `render_preview` en el modelo que lo evalúa y comprobar visibilidad.
5. Reiniciar/reload según cliente y volver a comprobar el catálogo. Si falla, NO declarar instalacion/arte aprobado.

Fuentes: https://github.com/MalloyTheDev/aseprite-mcp/blob/main/docs/CLIENTS.md , https://opencode.ai/docs/mcp-servers , https://antigravity.google/docs/mcp , https://hermes-agent.nousresearch.com/docs/user-guide/features/mcp , https://support.claude.com/en/articles/10949351-getting-started-with-local-mcp-servers-on-claude-desktop .
