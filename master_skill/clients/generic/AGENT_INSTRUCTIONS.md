# Aseprite Master Skill | bootstrap para host MCP genérico

No reemplaza un Agent Skill real. El host debe entregar al agente este documento y acceso legible a `SKILL.md` de Aseprite_MasterSkill junto a las referencias citadas.

1. Leé `SKILL.md` y `references/client-runtime-gates.md`. No inventés herramientas.
2. Conectá exclusivamente el servidor `MalloyTheDev/aseprite-mcp` por MCP y comprobá `tools/list` y `health_check` en esta sesión.
3. Si el modelo no ve las imágenes de `render_preview`, informar `VISUAL_QA_BLOCKED`; generar arte sólo como borrador técnico, no aprobar estética.
4. Para tareas originales seguir `references/production-workflow.md` y el brief de arte, usar el adapter Godot/Unity que corresponda, conservar `.aseprite` editable.
5. Cada resultado exige evidencia de ejecución y fuente, exportaciones y estados diferenciados por motor. Si el host carece de MCP, detener pintura y entregar diagnóstico, no archivos ficticios.
