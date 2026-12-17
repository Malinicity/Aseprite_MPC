# QA artístico + QA técnico | gates de entrega

## Separar tipos de aprobación

- **Command succeeded**: el MCP devolvió `ok` sin excepción y guardó archivo; no prueba estética.
- **Technical pass**: `validation.passed=true`, archivos y metadatos reales consistentes; no prueba estética.
- **Art pass**: mirada fría a 1x, silhouette/value, continuidad visual, referencias y dirección artística; puede emitir BLOCKER aunque la técnica pase.
- **Engine pass (por destino)**: Godot y/o Unity importaron y reprodujeron animaciones, materiales, pivotes, tiles y muestra in-game; no atribuirlo a Malloy sin test real de cada Editor.

## Gates priorizados

| Gate | Bloquea | Evidencia aceptable |
| --- | --- | --- |
| G0 Brief | Falta de vista, escala, palette o dirección de arte definida | art brief JSON/MD |
| G1 Source integrity | Archivo ausente, fuente aplanada sin justificación, cambio no autorizado | `.aseprite`, estado layers/tags, snapshot |
| G2 Content | Placeholder, 0 píxeles útiles, todas poses idénticas | preview con detalle visible y diferencias de pose |
| G3 Readability | Silueta indistinguible, material sin planos, escala errada | preview 1x + silhouette + value + scene context |
| G4 Consistency | Cambios de proporción, outline, paleta o ancho de píxel | filmstrip por direcciones, comparaciones |
| G5 Animation | Walk sin contacto, loop con salto, one-shot forzado a loop | tags/duraciones + `validate_loop` + reproducción observada |
| G6 Tileset | Seam/repetición, faltan transiciones, color en suelo compite con avatar | 3×3/5×5, border matrix, personaje en escena |
| G7 Export | No existe fuente, metadata/export incoherente, hitboxes anunciadas pero no integradas | `get_sprite_info`, validator, Godot/Unity Editor para el destino elegido |
| G8 Provenance | Uso indebido de referencia protegida/licencia desconocida | registro de origen / autor / permiso |

## Crítica fría

Evaluador recibe arte y brief sin explicación del autor. Primera impresión en 3 segundos: qué se reconoce, punto focal, composición, dificultad de lectura, identidad. Después revisar silhouette, material, paleta, outline, clusters, volumen, pose, contexto. Para escenas: depth hierarchy, repeated motifs, camino, áreas jugables, visual interest pacing. Para animaciones: motion arcs, contacts, volume conservation, timing, first/last seam y emoción.

Reportar por gravedad:
- `BLOCKER`: falso contenido, ilegibilidad jugable, colisiones visuales, infringimiento de brief, sprite corrupto, asset de otro autor reproducido.
- `MAJOR`: proporciones incoherentes, valores confusos, animación resbaladiza, luz contradice forma, seams visibles dominantes.
- `MINOR`: detalle local, clusters mejorables, color secundario, variación de repetición poco importante.

**No mezclar puntaje subjetivo con prueba determinista.** Un score 8/10 de LLM nunca suprime un BLOCKER.

## Iteración disciplinada

Snapshot de working source + export preview; elegir un arreglo de máximo impacto; segmentar la intervención en capas/coords/frame; aplicar; comparar A/B con mismo tamaño/fondo y orden anónimo; aceptar si mejora requisito crítico sin empeorar otro. Máximo 3 iteraciones por gate: cuando no mejora, registrar rework a nivel de diseño, no micro-pulido indefinido.

## Bandas observacionales (no criterios universales)

- Paleta: presupuestos por perfil; permitir overrides documentados para un asset especial.
- Cuadros duplicados: aviso por defecto; permitir holds intencionales con duración declarada.
- Opacidad: para sprite pixel-perfect con alpha, valores interiores 1–254 suelen indicar AA accidental; **permitidos** en humo/FX con justificación de estilo.
- Transparencia: exigir si contrato de sprite aislado lo pide; escenas de fondo no deben exigirse transparentes.
- Tile seam: comparar gradiente de frontera con interior, sin exigir igualdad byte a byte de primeros/últimos pixels.
- Complejidad: no multiplicar puntos de un score para decidir calidad visual; el contexto manda.

## Registro de review

Guardar `templates/review-report.json`: evaluador, timestamp, asset SHA, perfil, test run, notes, `blockers`, `majors`, `minors`, `proposed_fix`, `approved` y `reason`. Si `approved` desde IA que dibujó, registrar `self_review_only=true`.

## Advertencia de validación de release

`scripts/validate_assets.py` no puede comprobar de forma independiente las declaraciones `review.art_approved`, `review.mcp_readback_ok`, `review.godot_imported`, `review.engine_imports` y `review.evidence`: son attestaciones incluidas por el operador. `release_ready=true` significa que el manifiesto **declara** estas aprobaciones, no que el script haya abierto Aseprite o Godot. Para comprobarlo se necesitan capturas, logs, archivos, hashes y revisión humana o multimodal del arte. Un `review.blockers` no vacío fuerza `release_ready=false` aun con otras banderas afirmativas.


## Política multi-engine v3

Para manifest `aseprite_master.asset_manifest.v2`, el validador registra `engine_ready` **por destino**, condicionado a evidencia/atestados del Editor y QA. La propiedad `release_ready` exige **todos** los motores en `targets` y `art_approved` + `mcp_readback_ok` + sin blockers, aunque uno de los engines sí pase. El script NO puede validar visualmente la belleza y NO puede autenticar que el reporte Unity no fue fabricado; su JSON se marca `self_reported`. Para entregar `RELEASE_READY_VERIFIED` de estudio: videos, capturas, logs de test del Editor con versión y SHA de asset revisados por humano/crítico multimodal.
