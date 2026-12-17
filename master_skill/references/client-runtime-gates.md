# Puertas de ejecución agéntica: Skill ≠ MCP ≠ visión

| Gate | Evidencia real requerida | Fallo seguro |
| --- | --- | --- |
| S0 Skill descubierto | skill listado o invocado y `SKILL.md` leído por host | `SKILL_NOT_LOADED` |
| S1 MCP accesible | `tools/list` y `health_check` desde **esa misma app** | `BLOCKED_MCP` |
| S2 Aseprite funcional | salud `ok`, ruta binario, workspace correcto, roundtrip; no sólo proceso iniciado | `BLOCKED_EDITOR` |
| S3 Escritura verificada | `draw_*` real, `get_sprite_info` posterior, contadores cuando existan, preview de frame esperado | `AUTHORING_NOT_VERIFIED` |
| S4 Calidad visual | Modelo con imagen realmente visible, comparador 1x, crítico visual independiente o revisión humana explícita | `VISUAL_QA_BLOCKED` |
| S5 Entrega de engine | Godot/Unity abierto y importación/reproducción realmente comprobada; salida estática no basta | `ENGINE_NOT_TESTED` |

**No inferir cumplimiento de una marca/modelo.** En modelos locales con visión, comprobar que el host pasa imágenes del resultado MCP al contexto. Un host que transforme imágenes en texto o descarte bloques `Image` no puede realizar crítica visual. Modelos sin visión pueden construir briefs/metadata y aplicar reglas numéricas, pero necesitan un revisor visual externo.

La forma recomendada de autoinforme opcional es `templates/client-capability-report.json`; `python scripts/check_client_capabilities.py --report ...` es un **validador de consistencia de autodeclaraciones**, no una prueba de conexión. Nunca asciende el resultado a VERIFIED por sí mismo.

Usar un conjunto **mínimo** de herramientas para la tarea. 165 herramientas visibles pueden saturar el contexto de modelos pequeños; priorizar `health_check`, `get_sprite_info`, `create_sprite`, `draw_pixel_map`, `draw_pixels`, `get_pixels`, `render_preview`, `assess_sprite`, `validate_loop`, `add_tag`, `export_png`, `export_godot_spriteframes`, `export_slice_metadata`. Descubrir su esquema en vivo y no asumir soporte de filtrado selectivo en todos los hosts.
