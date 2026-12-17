# Auditoría forense multi-cliente v4 | 12 noviembre 2026

## Alcance, fuente, metodología

**Objeto inspeccionado:** ZIP v3.0 aportado por usuario `Aseprite_MasterSkill_v3.0_Unity_Godot_Forensic_2026-11-11(1).zip` (45 entradas, 231.065 bytes descomprimidos). Se verificó integridad ZIP, extracción segura, lectura de `SKILL.md`, `install.ps1`, `scripts/verify_skill.py`, `scripts/validate_assets.py`, referencias Godot/Unity, inventario de 165 herramientas y todos los tests Python existentes. **Baseline reproducible:** `python scripts/verify_skill.py` PASS, 46/46 tests. Los scripts/refs de arte se preservaron y el pipeline P0–P8 migró a `references/production-workflow.md` con el mismo contenido sustancial.

**Método:** análisis estático de ZIP adjunto, contrastes con documentación primaria publicada por cada fabricante/proyecto, pruebas unitarias aisladas del instalador, pruebas de generación y parsing de config, negative tests de autorización/rutas/rollback, revisión manual de rutas de código, contratos de QA y referentes de Godot/Unity. No se ejecutó el editor Aseprite, Codex Desktop, Claude Desktop, Antigravity, OpenCode, Hermes, Godot ni Unity en las instalaciones del usuario. Un archivo parseable es evidencia de sintaxis, no de conexión MCP.

## Hallazgos priorizados

| ID | Severidad | Hallazgo observado en v3 o riesgo de interoperabilidad | Remediación v4 | Criterio / residual |
| --- | --- | --- | --- | --- |
| F-01 | Alta | v3 sólo instalaba en `$HOME/.agents/skills`; Claude Desktop chat no carga desde esa carpeta y Hermes/Antigravity tienen directorios propios. | Instalador Python transaccional + PowerShell wrapper; ubicaciones por cliente y scope; Claude Desktop pasa a carga ZIP. | Destinos probados en directorios temporales; falta test en apps reales |
| F-02 | Alta | Descripción de `SKILL.md` v3 superaba límite de 200 caracteres documentado por Claude para skills custom. | Descripción reducida, validación automática. | `verify_skill.py` y regresión frontmatter; upload real pendiente |
| F-03 | Crítica funcional | Confundir «skill disponible» con Malloy conectado puede producir informes de arte inventados. | Gates S0–S5, separación MCP/skill/visión/engine, estado de autoinforme nunca certificado. | Auto-reporte no sustituye handshake, run real pendiente |
| F-04 | Alta | Los hosts usan configuraciones MCP incompatibles: `mcpServers`, `mcp_servers`, `mcp.servers`; YAML/TOML/JSON. | Generador propio de 5 fragmentos no destructivos; parser JSON y TOML + estructura YAML; trabajo con rutas absolutas. | Cada archivo debe integrarse en config real, sin reemplazar servers ajenos |
| F-05 | Alta | Modelos locales o contextos remotos pueden no recibir imagen MCP o acceso al filesystem Windows. | Gate `VISUAL_QA_BLOCKED` y guía de portabilidad con fallback; WSL no confunde `$HOME` de Linux y Windows. | Calidad estética sin modelo visual es no certificable |
| F-06 | Media | La lógica de montaje/copia de v3 estaba implementada en PowerShell, no ejecutable en entorno de tests aquí. | Núcleo de instalación migrado a Python y `install.ps1` reducido a wrapper; staged hash, rollback multi-destino. | PowerShell wrapper inspeccionado estáticamente; no ejecutado en Windows |
| F-07 | Alta | La instalación en múltiples destinos podía dejar actualizaciones parciales si el segundo fallaba. | Pre-staging de todos los destinos, snapshots transitorios, rollback inverso, no clobber por defecto. | Pruebas inyectan fallo durante staging y segundo rename; sin crash consistency ante apagado a mitad del cambio |
| F-08 | Media | `Claude Desktop` no es equivalente a `Claude Code`; una Desktop Extension `.mcpb` tampoco es un skill. | Documentación separa ZIP skills, MCP y `.mcpb` no generado. | Cargar ZIP y añadir servidor local manualmente |
| F-09 | Media | Atlas Godot y sprites Unity no comparten necesariamente pivotes, timings, hitboxes ni importador. | Conservados contratos v3 por motor; gate específico por cada destino. | Unity/Godot requieren importación y playback real |
| F-10 | Media | El host que expone 165 herramientas sin filtrado puede saturar modelos locales pequeños. | Guía de herramientas mínimas y descubrimiento `tools/list`; no filtrar con sintaxis no soportada. | Medir contexto/token budget en cada modelo local |
| F-11 | Media | Un `health_check` exitoso por otro cliente no acredita acceso del cliente actual. | Exigir validación por sesión/app activa. | Ejecutar en cada destino instalado |
| F-12 | Media | Rutas arbitrarias o supuestos de sandbox conducirían a escritura no deseada. | `ASEPRITE_MCP_ALLOW_ABSOLUTE=0`; generador no toca configs, instalador rechaza symlinks de destino y fuentes, rutas absolutas/traversal. | Malloy sandbox no protege de parser malicioso ni hardlinks internos |

## Matrix de formatos documentados

- **Codex Desktop:** `~/.agents/skills/` y `~/.codex/config.toml` con `mcp_servers`. Docs: https://learn.chatgpt.com/docs/build-skills
- **Claude Desktop chat/Cowork:** ZIP custom skill en `Customize > Skills` + MCP configurado aparte. Docs: https://support.claude.com/en/articles/12512180-use-skills-in-claude ; https://support.claude.com/en/articles/10949351-getting-started-with-local-mcp-servers-on-claude-desktop
- **Claude Code:** `.claude/skills/<skill>` o `~/.claude/skills`; no asumir equivalencia de config con Claude Desktop. Docs: https://support.claude.com/en/articles/14554922-claude-code-user-faq
- **Antigravity:** `.agents/skills` workspace y `~/.gemini/config/skills` global; MCP JSON `mcpServers`. Docs: https://antigravity.google/docs/skills ; https://antigravity.google/docs/mcp
- **OpenCode:** `.opencode/skills`, `.agents/skills`, `~/.config/opencode/skills`; `mcp.servers` con `type: local`, `command` argv y `environment`; skill ID por carpeta. Docs: https://opencode.ai/docs/skills ; https://opencode.ai/docs/mcp-servers
- **Hermes:** `~/.hermes/skills`, `.agents/skills` por repo confiado; `~/.hermes/config.yaml:mcp_servers`; CLI y Desktop dependen del entorno Hermes. Docs: https://hermes-agent.nousresearch.com/docs/user-guide/features/skills ; https://hermes-agent.nousresearch.com/docs/user-guide/features/mcp

## Límites y riesgos remanentes que NO se maquillan

- Ninguna app desktop se arrancó; la carga, approvals, tool transport, vision output y acceso a la aplicación real **no están validados end-to-end**.
- La configuración MCP generada usa `uv --directory <checkout> run aseprite-mcp`, sujeta a instalación de `uv`, checkout local legítimo, `ASEPRITE_PATH`, permisos del host y JavaScript/terminal hooks ajenos a este paquete.
- Claude Desktop upload puede activar skill en una ejecución distinta del Python local de Windows; scripts del ZIP no heredan acceso a archivos locales por magia.
- Sin modelo multimodal competente y canal MCP image-content funcional, producir reportes de validación no sustituye revisión estética de sprites 1x.
- En Hermes WSL puede no ser posible abrir el binario Windows de Aseprite de manera soportada; el skill **no afirma** esa compatibilidad hasta probarla o usar un puente específico.
- Subir un nuevo skill a varias apps genera duplicación de instalaciones; `README` define mantenimiento. Cambios posteriores en código de Malloy requieren su propia auditoría (corte de commit pinned en `references/forensic-audit.md`).

## Evidencia local y sign-off

La suite `python -m unittest discover -s tests -v`, el verificador `scripts/verify_skill.py`, `compileall`, parsing de fragmentos, instalación/rollback en temporales y checks de rutas deben anexarse en `release-report-v4.json`. Es una **auditoría dirigida por riesgo y consistencia**, no un pentest, una revisión línea a línea de todos los repos externos ni una certificación artística en motor.
