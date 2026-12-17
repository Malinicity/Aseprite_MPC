# MalloyTheDev/aseprite-mcp | Adaptador operativo verificado

**Commit auditado:** `ebf1f2bc16d8a59211e03a7ed44b545699697270`, proyecto `aseprite-mcp` v0.10.0, Python >=3.10, dependencias `mcp[cli]>=2.0.0`, `pillow>=12.3.0`, `pydantic>=2`. `docs/TOOLS.md` enumera 165 herramientas únicas. El catálogo cargado en la sesión manda si hubo actualizaciones.

## Configuración segura Codex Windows

Clonar una copia de Malloy fijada a commit o usar distribución confiable. Ejemplo de configuración por **checkout local** (sustituir rutas reales):

```toml
[mcp_servers.aseprite]
command = "uv"
args = ["--directory", "C:/Tools/aseprite-mcp", "run", "aseprite-mcp"]
env = { ASEPRITE_PATH = "C:/Program Files/Aseprite/Aseprite.exe", ASEPRITE_MCP_WORKSPACE = "C:/Aseprite-Art-Workspace", ASEPRITE_MCP_ALLOW_ABSOLUTE = "0" }
startup_timeout_sec = 30
```

Este ejemplo no afirma conocer la ruta del usuario. Si Codex ya tiene `mcp_servers.aseprite`, no duplicar una segunda entrada, sino inspeccionar la existente. Tras editar config, reiniciar Codex y usar `health_check` en un workspace desechable. Nunca registrar secretos en TOML.

## Modelo operativo esencial

- **Headless file-based**: Malloy abre y guarda archivos en cada operación Aseprite. `open_in_editor` es acompañante GUI, NO puente interactivo equivalente al modo Live Pebbly.
- Rutas relativas al `ASEPRITE_MCP_WORKSPACE`; no rutas absolutas por defecto. Windows bloquea device filenames, ADS, escapes y junctions externas en versión auditada.
- Índices de frames **1-based** y coordenadas `(0,0)` top-left (y crece hacia abajo). Rect width/height son conteos; `draw_ellipse` usa centro y radio impar; `draw_ellipse_in_box` usa rect exacto y es preferible para cajas pares.
- Ediciones `draw_*` sobre fuente existente se guardan in-place. Operaciones de nuevo archivo usan no-clobber; rutas de salida multiarchivo comprueban destinos. **Snapshot de trabajo antes de iteración**.
- `get_pixels` tiene lectura de hasta 4096 píxeles por llamada. Leer por tiles cuando superficie es grande.
- `apply_operations` soporta sólo subset explícito de ops (leer `core/oplib.py` / rechazo de op desconocida), máximo 500 por batch. `dry_run` verifica forma, no existencia real de capas/cels ni semántica visual.
- `health_check`: requiere Aseprite hallado, workspace usable y roundtrip de edición/exportación. `ok` no es arte aprobado.

## 165 herramientas, inventario corroborado con docs/TOOLS.md

### Sprite lifecycle (10)
`convert_background_to_layer`, `convert_layer_to_background`, `create_sprite`, `crop_sprite`, `flatten_sprite`, `resize_canvas`, `save_sprite_as`, `scale_sprite`, `set_color_mode`, `trim_sprite`.

### Inspection and preview (6)
`assess_sprite`, `diff_sprites`, `get_pixels`, `get_sprite_info`, `list_sprites`, `render_preview`.

### Layers (8)
`add_group_layer`, `add_layer`, `duplicate_layer`, `merge_layer_down`, `move_layer`, `remove_layer`, `rename_layer`, `set_layer_properties`.

### Frames (7)
`add_frame`, `duplicate_frame`, `move_frame`, `remove_frame`, `reverse_frames`, `set_all_frame_durations`, `set_frame_duration`.

### Animation logic (6)
`apply_timing_curve`, `offset_cels`, `smear_frame`, `squash_stretch_pass`, `tween_cels`, `validate_loop`.

### Tags (3)
`add_tag`, `remove_tag`, `set_tag`.

### Cels (10)
`copy_cel`, `delete_cel`, `get_cel`, `get_properties`, `link_cels`, `set_cel_opacity`, `set_cel_position`, `set_cel_z_index`, `set_properties`, `unlink_cels`.

### Drawing (11)
`clear_layer`, `draw_curve`, `draw_ellipse`, `draw_ellipse_in_box`, `draw_line`, `draw_pixel_map`, `draw_pixels`, `draw_polyline`, `draw_rectangle`, `fill_area`, `fill_layer`.

### Brushes/symmetry (4)
`draw_brush`, `draw_symmetric_pixels`, `mirror_layer`, `stamp_pattern`.

### Shading/light (10)
`contact_shadow`, `dither_band`, `gradient_map`, `outline_smart`, `seam_occlusion`, `shade_facets`, `shade_region_by_light`, `shift_along_ramp`, `specular_highlight`, `surface_emission`.

### Selection (6)
`deselect`, `get_selection`, `invert_selection`, `modify_selection`, `select_by_color`, `select_region`.

### Effects and correction (14)
`add_drop_shadow`, `add_outline`, `adjust_brightness_contrast`, `adjust_hue_saturation`, `apply_color_curve`, `cast_shadow`, `desaturate`, `fill_checkerboard`, `fill_gradient`, `glow`, `invert_colors`, `normalize_edge_runs`, `remove_stray_pixels`, `replace_color`.

### Text (1)
`draw_text`.

### Tilemaps (8)
`add_tile`, `create_tilemap_layer`, `fill_tile`, `fill_tilemap`, `get_tilemap`, `paint_tile_pixels`, `set_tile`, `set_tiles`.

### Image stamping and import (3)
`draw_image_base64`, `import_spritesheet`, `stamp_file`.

### Palette (15)
`add_palette_color`, `cycle_palette`, `extract_palette`, `generate_ramp`, `get_palette`, `list_palette_usage`, `load_palette`, `quantize_palette`, `ramp_between`, `ramp_from_art`, `resize_palette`, `set_palette`, `set_palette_color`, `set_transparent_color`, `sort_palette`.

### Slices (4)
`add_slice`, `list_slices`, `remove_slice`, `set_slice`.

### Transform (2)
`flip_sprite`, `rotate_sprite`.

### Export and import (12)
`export_frames`, `export_gif`, `export_layer`, `export_layers`, `export_motion_trail`, `export_onion_skin`, `export_png`, `export_spritesheet`, `export_spritesheet_packed`, `export_tag_gif`, `export_tags`, `import_image`.

### Engine presets (2)
`export_godot_spriteframes`, `export_slice_metadata`.

### Minecraft (4)
`export_minecraft_texture`, `validate_minecraft_texture`, `write_pack_mcmeta`, `write_texture_mcmeta`.

### Reference (2)
`add_reference_layer`, `import_reference_sequence`.

### High-level workflows (9)
`create_character_sprite`, `create_icon_set`, `create_rpg_item_sheet`, `create_tileset_project`, `export_game_asset_bundle`, `make_4_frame_idle_animation`, `make_8_direction_walk_template`, `scaffold_cycle`, `validate_sprite_for_game_export`.

### Declarative asset spec (4)
`build_asset_from_spec`, `plan_asset_spec`, `validate_asset_against_spec`, `validate_asset_spec`.

### Batch, GUI, health (4)
`apply_operations`, `gui_available`, `open_in_editor`, `health_check`.

**Nota:** categorías suman 165; no confiar en los contadores del README/descripcion GitHub, registrar listado dinámico con `health_check`.

## Recetas operativas con nombres reales

- Píxel preciso: `draw_pixel_map` con `rows` y `legend` (inspeccionar firma), `get_pixels(format="map")`; `draw_pixels` para detalles discretos.
- Palette: `generate_ramp` → `set_palette` → dibujo → `assess_sprite(ramp=...)` → `quantize_palette` sólo cuando sea explícito y en copia.
- QA: `render_preview(... views=["color","value","silhouette","actual"])` → `assess_sprite` → `diff_sprites` → critica visual.
- Walk: `make_8_direction_walk_template` crea TAGS Y FRAMES, luego **dibujar poses reales** por dirección, `set_frame_duration`, `validate_loop(tag=...)`, `export_motion_trail`.
- Tiles: `create_tileset_project` crea base, `paint_tile_pixels`/`add_tile` refina, `set_tiles` arma test, `get_tilemap` inspecciona; no es `TileSet` Godot.
- Export: `export_godot_spriteframes` `.tres+packed png+json` y `export_slice_metadata` para pivotes y colisiones; Godot necesita integrar esos datos.
- Bundle: `export_game_asset_bundle(allow_defects=False)` puede rechazar por defectos medibles; si falla, corregir, no desactivar gate.

## Semántica de error

1. Verificar respuesta `ok` si existe.
2. Para manifiestos de validación leer `validation.passed`, `validation.errors`, `validation.warnings`.
3. Para operaciones de dibujo leer contadores realmente presentes; campos ausentes **no equivalen a cero**.
4. Para export revisar rutas reales y `created_files`; nunca afirmar que el `.tres` apunta al `res://` correcto hasta importarlo en Godot.

## Headless: prohibiciones importantes

La documentación `docs/HEADLESS.md` de Malloy documenta comandos UI que fallan o devuelven éxito sin efecto bajo `-b` (por ejemplo play/zoom/screenshot de UI) y `Ink.SHADING`/gradients UI problemáticos. Usar el código propio de shading/gradiente del MCP y su `render_preview`, no inventar instrucciones Lua UI.

## Auditoría estática para drift upstream

Ejecutar `python scripts/audit_malloy_checkout.py --repo <CHECKOUT>` antes de actualizar MCP; debe mostrar commit auditado, 165 herramientas en documentos y definiciones presentes. Si falla, revisar diff y los contratos. **No sustituye una prueba en Aseprite.**
