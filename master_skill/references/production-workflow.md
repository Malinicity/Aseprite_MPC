# Flujo artístico único P0–P8 | clientes y motores

Este documento es obligatorio para producción real. Los clientes solo cambian la conexión MCP y la disponibilidad de visión/herramientas, no las reglas de arte.

## Pipeline de producción (un solo núcleo, para cualquier motor)

**P0 | Seguridad y preflight.** `health_check` debe devolver Aseprite detectado, workspace y round-trip correcto. `get_sprite_info` en fuentes existentes. Si falta MCP: `BLOCKED_MCP` y detener cualquier afirmación de pintura; no recurrir a archivos supuestamente renderizados.

**P1 | Dirección de arte.** Completar `templates/style-bible.json` y `templates/art-brief.json`: propósito, `asset_id`, perfil, cámara, escala, footprint en mapa, paleta/ramps, luz, hue-shift, contorno, silueta, reglas de outline, puntos de apoyo, layers, tags, longitudes, cuadro de bioma y metas visuales. Para lotes, producir *calibration pack* con héroe (4/8 direcciones), criatura distinta, árbol, suelo 3×3, interfaz y escena 1x antes de escalar.

**P2 | Bloqueo semántico.** Bocetos y partición por funciones, no pixel noise: grandes masas → negativos → profundidad → materiales → luz pintada → pequeñas marcas narrativas. Para estética Eastward-like técnica: suelo, paredes, techos, vegetación y FX en módulos con posiciones/pivotes claros para sorting/culling/oclusión.

**P3 | Autoría ejecutada.** Crear `.aseprite` real y capas (`create_sprite`, `add_layer`, `add_group_layer`). Establecer rampas (`generate_ramp`, `set_palette`). Dibujar silueta (`draw_rectangle`, `draw_ellipse_in_box`, `draw_polyline`, `fill_area`), pulir píxel a píxel (`get_pixels(format="map")` + `draw_pixel_map` o `draw_pixels`). `apply_operations(..., dry_run=True)` valida argumentos, no simula runtime; ejecutar y comprobar `pixels_written`, clipping, máscara y `get_sprite_info`. Para sujetos complejos: referencia **original** revisada e importada (`import_image`/`import_spritesheet`) si el sistema puede producirla; de otro modo no fingir calidad fotográfica desde primitivas.

**P4 | Pasadas artísticas con feedback.** Silueta en 1x; escala/proporciones; valor en gris; planes de material y reflejos; outlines por luz; clusters sin banding/jaggies/falsos AA; detalle narrativo; contacto del pie; contraste contra el bioma. Tras cada pasada visible `render_preview(views=["color","value","silhouette","actual"])` y, cuando aplique, `assess_sprite`. No aceptar una revisión solo textual cuando el preview esté disponible.

**P5 | Animación y tilecraft.** Planear key poses antes de inbetweens. Caminata con contacto/down/pass/up por cada pierna cuando proceda, timings no necesariamente uniformes, foot anchoring, volumen constante, sin repetición artificial. `validate_loop` por tag, `export_motion_trail` y filmstrip. Para tiles: prueba de repetición 3×3, conjuntos de bordes/transiciones/corners, variaciones no repetitivas y prueba de contexto 5×5. Animaciones no-loop para ataques/muerte (contrato por motor).

**P6 | Crítica y corrección acotada.** Brief + previews 1x/zoom/grises + atlas/timeline para crítico independiente. Findings `BLOCKER/MAJOR/MINOR` con coordenadas, evidencia y una corrección prioritaria. Snapshots, diffs A/B cegados; máximo tres ciclos por gate; revertir correcciones peores. Si quedan bloqueos: `REWORK_REQUIRED`, no `DONE`.

**P7 | Empaquetar y verificar por motor.** Fuente editable, PNGs sin deformación, JSON rects/tags/durations, atlas si aplica; usar únicamente el adapter elegido. Validar `scripts/validate_assets.py` en manifest v2 y metadata de render. Godot: importación real + reproducción + pivotes + colisiones/tiles cuando requeridos. Unity: importador de `.aseprite` compatible, sprites/clips, import-mode correcto, Pixel Perfect según pipeline, pruebas de Tilemap y 2D lights según brief, evidencia desde Editor. Un resultado de `audit_unity_project.py` es **preflight estático**, no prueba del Editor.

**P8 | Informe verificable.** Entregar rutas, fuente, manifests, capturas/contact sheets, diferencias, tiempos de frames, configuración de importación, warnings, arte rechazado, `engine_verified` por motor y resumen de deuda. `DONE` solo si el destino solicitado fue probado; de lo contrario `ART_EXPORTED_ENGINE_NOT_TESTED`. Ver estados en `references/quality-gates.md`.

## Ruta proporcional para cambios pequeños

Inspeccionar estado con `health_check`/`get_sprite_info`; copiar fuente existente, corregir región específica, comparar `diff_sprites` + `render_preview`; validar arte y destino afectado. No hacer un *world brief* nuevo por un píxel cambiado.


### Protocolo cuando el host no puede ver imágenes

`render_preview` puede devolver bytes que un modelo de texto no puede inspeccionar. En ese caso no declarar ART_APPROVED. Registrar `VISUAL_QA_BLOCKED`, conservar imagenes de evidencia y pedir revisión en un host multimodal capaz. Un análisis numérico de `assess_sprite` no suple el juicio artístico.

### Protocolo de evidencia reproducible

Registrar versión de cliente, salida `health_check` redactada, nombres exactos del catálogo usado, filename, frame, tag, paleta, PNG de revisión 1x y ampliación, informe de crítico y estado de importación Godot/Unity si es requerido. Las rutas de Windows/WSL deben provenir de la instalación real; no traducirlas por intuición.
