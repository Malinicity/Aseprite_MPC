# Portabilidad real para modelos locales

Un modelo local ejecutado con Ollama, LM Studio, llama.cpp, vLLM o similares **no recibe Agent Skills ni MCP automáticamente**. Es el *host/orquestador* (OpenCode, Hermes, otro cliente MCP) el que descubre `SKILL.md` y transporta herramientas e imágenes. Portabilidad del formato no equivale a compatibilidad de cualquier modelo.

## Requisitos mínimos en runtime

- Invocación MCP real con schemas y manejo de resultados de error, archivos, imágenes y text blobs.
- Budget de contexto suficiente para instrucciones + tools; si el host no reduce la superficie, 166 herramientas son problemáticas para modelos pequeños. Usar herramienta por etapas o filtrado de tools en host si existe.
- Visión real end-to-end: el **modelo** debe ver la imagen PNG del resultado `render_preview`, no una descripción inventada. Sin esto no se aprueba calidad estética.
- Autorización explícita para ejecutar Python/PowerShell, instalar deps o editar proyectos. Skill no transporta privilegios.
- Versiones de Aseprite y recursos por cliente detectadas antes del trabajo. Si Claude usa una ejecución remota, su Python local puede no ser el de Windows.

## Host sin descubrimiento de skills

Usar `clients/generic/AGENT_INSTRUCTIONS.md` como mensaje de contexto, adjuntar/permitir acceso a `SKILL.md` + referencias necesarias y conectar Malloy por MCP. El fallback es **degradado**: no llamar al producto «compatible» hasta pasar gates reales. Si el host no soporta MCP, no puede ejecutar el pipeline. Si sólo acepta texto, puede producir briefs y planes, no firmar arte original generado.
