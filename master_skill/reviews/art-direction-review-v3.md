# Evaluación de dirección artística | v3.0, 11-11-2026

**Perspectiva:** director de arte principal de estudio, 20 años en proyectos 2D/3D, especialidad en pixel art de alta definición, identidad visual y pipeline con IA. **Tipo de evaluación:** crítica estática del diseño artístico y criterios de aceptación; **sin imágenes originales generadas en esta revisión** y sin sesión real de Godot/Unity. Este documento NO es un certificado de que los assets finales sean buenos.

## Veredicto

**Aceptación condicional para piloto artístico, NO aceptación como catálogo de assets de calidad comercial.** La metodología impone suficientes restricciones para exigir calidad, pero ningún documento convierte al LLM en animador de primer nivel ni reemplaza una revisión de arte con imágenes y movimiento. El primer lote debe aprobarse visualmente como conjunto, en ambos motores cuando se soliciten los dos.

## Inspección adversarial del pipeline

| ID | Severidad antes | Problema / punto ciego | Evidencia del skill v3.0 | Resultado |
|---|---|---|---|---|
| ART-3-01 | BLOCKER | Se confundía entregar estructura con terminar un personaje | `SKILL.md` contrato scaffold≠arte, `malloy-integration.md`, `validate_assets.py` compara frames y píxeles | **Resuelto como política y prueba estática**, pendiente ver sprite real |
| ART-3-02 | BLOCKER | Godot y Unity podían recibir arte aparentemente idéntico pero visualmente distinto por escalado/luces | `cross-engine-parity.md`, `engine-routing.md`, `unity-pixel-lighting.md`, `godot-export.md` | **Diseño corregido**, pendiente comparativa capturada de motores |
| ART-3-03 | HIGH | Un estilo SNES-HD podía confundirse con software-HD suavizado o con restricción literal SNES | `snes-hd-style.md`, controles de cluster, outline, resolución virtual y paletas | **Resuelto en brief**, criterio final: imagen real 1x/2x |
| ART-3-04 | HIGH | «Parecido a Eastward» podía degenerar en un filtro Bloom | `eastward-cinematic-style.md`, separación de materiales/roof/foreground y valores | **Resuelto como lenguaje de producción**, no se prometen copias ni look automatizado |
| ART-3-05 | HIGH | Normal maps de iluminación 2D generadas sin un modelo de superficie coherente | `unity-pixel-lighting.md`, `eastward-cinematic-style.md`: UV, silhouettes, dirección de luz, máscara/paleta | **Mitigado**, requiere validación visual por luz y cámara |
| ART-3-06 | HIGH | Autotile aislado aprobado pese a transiciones feas en mapa | `tiles-biomes.md`: 3×3 y 5×5, variedad controlada, character-on-ground | **Mitigado**, salida de engine aún manual |
| ART-3-07 | HIGH | Un walk de 8 frames duplicados da ilusión de animación «completa» | `character-animation.md`, `validate_loop`, filmstrip, frame diversity y notas de contacto | **Mitigado**, el script sólo encuentra casos triviales; juicio dinámico obligatorio |
| ART-3-08 | HIGH | Ambientes muy detallados compiten con personaje y HUD | `portfolio-consistency.md`, calibración de escala, color script, 1x context | **Resuelto en criterios**, aún debe pintarse y revisarse |
| ART-3-09 | MED | Luces RGB de URP crean incontables tonos fuera de rampa SNES-HD | Tres modos lighting, camino painted y experimental quantized; A/B luces y profiler | **Mitigado**, NO hay shader Unity cuantizado ya implementado |
| ART-3-10 | MED | Evaluador IA aprueba su propio trabajo por sesgo | Crítico independiente, crit cold-read, blockers, 3 intentos, A/B snapshot | **Mitigado**, sin crítico separado dejar `self_review_only` explícito |
| ART-3-11 | MED | Arte basado en IP ajena sin permiso | `source-provenance.md`, originalidad y registro de procedencia | **Mitigado**, autorización individual en import de referencias |

## Alineación artística por perfil

**SNES-HD:** silueta y anatomía por función jugable; hue shifts deliberados y rampas limitadas; evitar pillow shading, bandas que no describen volumen, texturizado uniforme y halos tras postprocesado. La fidelidad visual se juzga a la escala de reproducción y junto con UI/terreno, no con zoom al 800 %. Un sprite de 64–128 px puede ser apropiado en un juego moderno, pero su detalle sólo cuenta si se lee en juego.

**Cinemático basado en proceso Eastward:** arquitectura por módulos, mapa de luz pintado, sorting de tejados/copa/troncos, pistas atmosféricas limitadas y profundidad sin ensuciar la ruta jugable. Godot y Unity usan técnicas visuales semejantes, **no** el mismo shader ni el motor original de Pixpil. Las capturas 1x con cámara en movimiento son las pruebas de atmósfera, no un gif de una sola pared.

**Pedro Medeiros:** se toman enseñanzas generales (silhouette-first, keyframes, vegetación, fluids, top-down), sin incorporar GIFs CC BY ni atribuirles assets producidos por nosotros.

## Calibración obligatoria de portafolio

Antes de producción masiva: crear **un héroe top-down 3/4 de 4 direcciones con `idle`/`walk`**, un enemigo anatómicamente diferente, un árbol de varios planos, terreno base y transición 3×3/5×5, un objeto interactivo de emisión/luz y una escena con los seis juntos. QA: día/noche, todas las direcciones, walk al tiempo real, 1x, 2x, paleta/material, primer plano y fondo, cámara móvil, personaje caminando detrás/delante del árbol. Exportar mismo origen a los motores solicitados y comparar side-by-side sin asumir equivalencia.

## Rechazo profesional obligatorio

1. Si el héroe se reconoce sólo con zoom enorme o tiene pies flotantes, `ART_REWORK`.
2. Si un tile luce bien solo pero deja seams repetido, `TILE_REWORK`.
3. Si Bloom/Light2D elimina hit-feedback, volumetría o paleta del avatar, `LIGHTING_REWORK`.
4. Si todos los recursos parecen de juegos distintos, `STYLE_BIBLE_REWORK`.
5. Si un motor importa bien pero el otro desordena pivotes/timing, ese motor queda `ENGINE_NOT_VERIFIED`; no se modifica silenciosamente la fuente de arte aprobada.

## Limitaciones explícitas

No se evaluó ninguna imagen real ni se aprobó lote de producción. **Aprobación del documento:** apto para prueba piloto controlada. **Aprobación artística del juego:** pendiente generación y observación real.
