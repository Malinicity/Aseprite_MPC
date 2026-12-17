# Compatibilidad real por cliente | corte 2026-11-12

El estándar común es el directorio `aseprite-master-skill/SKILL.md` con frontmatter YAML de `name` y `description` más archivos de apoyo. Los **servidores MCP son independientes** del skill: habilitar uno no instala el otro. Los ejemplos son para usuarios que ya tienen Malloy instalado o su checkout local.

| Host | Skills (ubicación global) | MCP Malloy | Activación | Condición |
| --- | --- | --- | --- | --- |
| Codex Desktop / CLI | `$HOME/.agents/skills/aseprite-master-skill` | `$HOME/.codex/config.toml`, `mcp_servers.aseprite` | `$aseprite-master-skill` o automático | Skill y servidor configurados, herramientas detectadas |
| Claude Desktop (chat/Cowork) | **ZIP importado en Customize > Skills**; no hay copia local documentada para skills de chat | Conectar MCP local/desktop extension por separado | Automática desde descripción | No asumir que ZIP cloud ejecuta Python en el equipo local |
| Claude Code (incluido surface Code en desktop) | `$HOME/.claude/skills/aseprite-master-skill` | Config Claude Code MCP independiente | `/aseprite-master-skill` o automático | Directorio Claude Code ≠ upload Claude Desktop |
| Antigravity App/IDE | `$HOME/.gemini/config/skills/aseprite-master-skill` | `~/.gemini/config/mcp_config.json` | `/aseprite-master-skill` o automático | Puede requerir recarga; `workspace/.agents/skills` para proyecto |
| OpenCode CLI/desktop | `$HOME/.config/opencode/skills/aseprite-master-skill` | `opencode.json(c)` → `mcp.servers.aseprite` | `@aseprite-master-skill` o automático | Su skill ID es la carpeta, no el campo `name` |
| Hermes Agent (incl. Hermes Desktop) | `$HOME/.hermes/skills/aseprite-master-skill` **en el SO donde corre Hermes** | `~/.hermes/config.yaml` → `mcp_servers.aseprite` | `/aseprite-master-skill` | Si corre bajo WSL, instalar *en WSL*, no en `C:\Users` de Windows |
| Otro cliente local MCP | Puede no existir descubrimiento de skills | Depende de su soporte stdio/HTTP | Adjuntar instrucciones de `clients/generic/AGENT_INSTRUCTIONS.md` | No hay garantía de ejecución visual ni de herramientas |

**Workspace:** para Codex/Antigravity/Hermes en un repo con skills confiables, `.agents/skills/aseprite-master-skill` es la ruta compartida (OpenCode también la lee); para Claude Code, `.claude/skills`. Hermes puede pedir `hermes skills trust` en repos no confiados. Para instalaciones globales separar carpetas específicas y no crear copias ocultas.

## Distinción crítica Claude

Claude Desktop **chat** soporta upload de ZIP en `Customize → Skills`; una habilidad cargada allí no equivale a un directorio local con capacidad de ejecutar tus scripts y acceder a la instalación local de Aseprite. La conexión al MCP local debe configurarse en Claude Desktop y probarse desde la conversación. Claude **Code** lee `~/.claude/skills` y tiene su propio proceso de acceso a herramientas. No anunciar un `.mcpb` si no se empaquetó y probó una Desktop Extension real.

## URLs oficiales consultadas

- Codex: https://learn.chatgpt.com/docs/build-skills
- Claude skills: https://support.claude.com/en/articles/12512198-how-to-create-custom-skills ; https://support.claude.com/en/articles/12512180-use-skills-in-claude
- Claude Desktop MCP: https://support.claude.com/en/articles/10949351-getting-started-with-local-mcp-servers-on-claude-desktop
- Antigravity skills y MCP: https://antigravity.google/docs/skills ; https://antigravity.google/docs/mcp
- OpenCode skills y MCP: https://opencode.ai/docs/skills ; https://opencode.ai/docs/mcp-servers
- Hermes skills y MCP: https://hermes-agent.nousresearch.com/docs/user-guide/features/skills ; https://hermes-agent.nousresearch.com/docs/user-guide/features/mcp

**Estado:** compatibilidad de formato basada en documentación y archivos inspeccionados; conexión en aplicaciones del usuario NO probada desde este entorno.
