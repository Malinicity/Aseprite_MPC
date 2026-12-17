# PGF dentro del MCP: qué hace, cómo usarlo y qué NO hace

PGF genera, de forma determinista y sobre rejilla entera, **bases semánticas** (cada píxel pertenece a una región: `HEAD`, `TORSO`, `NEAR_ARM`, `FOOT`…) y las materializa como `.aseprite` con una capa por región. Es una base para refinar, no arte final: `SEMANTIC_BASE_READY` ≠ `ART_APPROVED`.

## Herramientas

| Herramienta | Para qué |
| --- | --- |
| `pgf_generate_character_views` | 4 vistas (right, left, front, back) de un personaje; tags `right/left/front/back`. |
| `pgf_generate_clip` | Clip `walk` / `idle` de una vista; tag con el nombre del movimiento. |
| `pgf_generate_asset`, `pgf_generate_npc`, `pgf_generate_monster` | Un asset, un NPC o un monstruo. |
| `pgf_illuminate_asset` | Versión con luz aplicada. |
| `pgf_generate_world`, `pgf_generate_biome_pack` | Mundos y paquetes de bioma. |
| `pgf_synthesize_sfx` | Efectos de sonido (WAV). |

## Regla de coherencia: pasar el mismo diseño a las vistas y al clip

`pgf_generate_character_views` y `pgf_generate_clip` aceptan **los mismos parámetros de aspecto** (`role`, `hair_style`, `expression`, `skin`, `hair`, `cloth`, `trousers`, `leather`, `accent`) con los mismos valores por defecto. Si las vistas se generan con colores propios y el clip sin ellos, el clip sale con la paleta por defecto y no coincide con el personaje. Usar siempre los mismos valores y la misma `seed`.

## Qué es un walk y un idle correctos

- **Walk:** 8 poses distintas (contacto, bajada, paso, subida en cada pierna). El pie apoyado se desliza hacia atrás; el pie libre se adelanta con la rodilla flexionada. Desde delante y detrás el paso se lee como profundidad (arriba/abajo), no como un vaivén lateral. Los brazos cuelgan y contrabalancean.
- **Idle:** 8 poses con respiración (cabeza y brazos) y un parpadeo. Desde atrás el parpadeo no se ve, por lo que ahí hay 7 poses distintas y no 8.
- Referencia de la industria: 8 frames son el equilibrio habitual entre economía y fluidez; más de 8 es una decisión estética.
- `validate_loop` avisa de `contact_edge_stable` (la fila más baja del dibujo cambia 2–4 px) en walks de PGF: es la profundidad del dibujo (en 3/4 el pie lejano va más arriba; de frente o de espaldas el paso baja o sube en pantalla), no un hundimiento. Anclar en el motor por el pivote del pie (`add_slice` con pivote), nunca por el borde inferior del dibujo. Las duraciones salen uniformes (100 ms): alargar los frames de contacto con `set_frame_duration`.
- Comprobar siempre con `render_preview(frames=[1..8])` y `validate_loop`; un frame en reposo del clip es idéntico a la vista estática.

## Flujo recomendado

1. `master_skill_get_guidance("references/style-profiles.md")` y elegir perfil (`get_style_profile`).
2. `pgf_generate_character_views` con el diseño.
3. `pgf_generate_clip` por vista y movimiento, **con el mismo diseño y seed**.
4. Refinar a mano sobre las capas: `draw_pixel_map`, `shade_region_by_light`, `outline_smart`.
5. `assess_sprite`, `validate_sprite_against_style`, `validate_loop`.
6. `export_game_asset_bundle` / `export_godot_spriteframes`; manifiesto con `master_skill_validate_manifest`.

## Límites honestos

- Lienzo nativo 96×96 y proporciones de 3–5 cabezas: no produce chibi ni sprites de 16×24 (ver `references/style-profiles.md`).
- La vista izquierda es el espejo de la derecha.
- Sus vistas laterales llevan ruido: un personaje de ejemplo midió ~119 píxeles aislados, por encima del umbral de `hd2d`; limpiar con `remove_stray_pixels` o a mano.
- La QA de PGF verifica regiones, paleta y fragmentación, no belleza.
