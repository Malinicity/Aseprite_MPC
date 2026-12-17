# Fuentes, atribución y derechos

## Principio de reutilización

El MasterSkill es un texto original de prácticas, reglas y contratos de producción. Los repositorios de terceros se utilizaron como evidencia de capacidades y como investigación de técnicas generales. No se copiaron ni se redistribuyen sus SKILL.md, ejemplos, binarios, imágenes, paletas propietarias, shaders o partes sustanciales de su documentación. Cualquier futura copia de código debe pasar por revisión individual de licencia y atribución.

| Fuente | Licencia/estatus revisado | Uso autorizado en este skill |
| --- | --- | --- |
| MalloyTheDev/aseprite-mcp | MIT | APIs descritas con nombres verificables, guía original, sin código copiado |
| with-pebbly/aseprite-ai-artist | MIT | Idea abstracta de pipeline/QA, sin comandos incompatibles ni texto copiado |
| omer-metin/skills-for-antigravity | Apache-2.0 | Principios técnicos resumidos y atribuidos |
| willibrandon/pixel-plugin | MIT | Reglas de animación/exportación reescritas, sin ejecutables |
| saint11/Saint11Tutorials | CC BY 4.0 | Referencia a tutoriales y temas, sin incorporar GIFs (si se usa una imagen futura: acreditar autor, enlace y cambios) |
| SalvaPixel/PixelLight | MIT | Ideas generales de lighting/palette grid; no shader copiado |
| azagaya/laigter | GPL-3.0 | Posible herramienta externa opcional, código NO incorporado |
| Aseprite docs/API | Documentación oficial, respetar su licencia | Enlaces y explicación técnica propia |
| Eastward (Pixpil) | Juego comercial protegido | Estudio del proceso descrito por sus creadores; nunca usar sprites, personajes, mapas ni diseños reconocibles |

Enlaces directos + commits y alcance en `forensic-audit.md`. Las técnicas de una industria son conocimiento general; no presentar atribución académica como licencia para copiar assets.

## Regla para el agente

Antes de importar una referencia, registrar `author`, `source_url`, `license`, `user_provided`, `permitted_use` y `reference_kind` (foto / boceto / paleta / imagen generada). Si los permisos no están claros, usarla sólo para comentarios generales y producir un diseño original nuevo. Para material generado por IA, registrar el modelo y la configuración cuando sean conocidos; no inventarlos.

## Investigación Unity añadida en v3.0

- **Unity 6.6/6.3, paquetes, documentación oficial:** fuentes de verdad sobre APIs, versión de editor, Aseprite Importer, Pixel Perfect, URP lights, normal/mask map, Tilemap Extras. No se copió documentación ni código de Unity dentro de este skill: https://docs.unity.com/en-us/engine/6000.6/manual/unity2d/2d-urp/2d-pixelperfect ; https://docs.unity.com/en-us/engine/6000.6/manual/unity2d/2d-urp/2d-index/secondary-textures ; https://docs.unity.com/en-us/engine/6000.6/manual/packages-list/packages-all/pack-safe/com-unity-2d-aseprite .
- **Unity-Technologies/skills**, commit `60f95e6d4beaeacf4dfdff7829ec9b35008a0be0`: consultados skills de Pixel Perfect, tile palette/RuleTile, Sprite Editor, SpriteAtlas y postprocesado. Ideas transformadas a guías originales, sin redistribuir sus recursos: https://github.com/Unity-Technologies/skills . La licencia del repositorio debe comprobarse por archivo antes de reutilizar código.
- **Unity 2D Renderer samples** de Unity Technologies: repositorio de ejemplos histórico, NO patrón directo para 6.6 sin migración; se cita como referencia adicional, no dependencia: https://github.com/Unity-Technologies/2d-renderer-samples .

## Portabilidad multi-cliente, corte v4.0 (2026-11-12)

Documentación primaria añadida sin copiar código/skills de terceros: [Claude Skills](https://support.claude.com/en/articles/12512198-how-to-create-custom-skills), [Claude Desktop local MCP](https://support.claude.com/en/articles/10949351-getting-started-with-local-mcp-servers-on-claude-desktop), [Codex Skills](https://learn.chatgpt.com/docs/build-skills), [Antigravity Skills](https://antigravity.google/docs/skills), [Antigravity MCP](https://antigravity.google/docs/mcp), [OpenCode Skills](https://opencode.ai/docs/skills), [OpenCode MCP](https://opencode.ai/docs/mcp-servers), [Hermes Skills](https://hermes-agent.nousresearch.com/docs/user-guide/features/skills), [Hermes MCP](https://hermes-agent.nousresearch.com/docs/user-guide/features/mcp).

Esta información sustenta rutas, formatos de configuración y limitaciones de host, **no** permisos ni ejecución probados en las apps. Las mejoras de instalación y pruebas son código original del Master Skill. Repositorio Malloy sigue fijado al commit de `references/forensic-audit.md`; verificado HEAD a la fecha (sin cambios).
