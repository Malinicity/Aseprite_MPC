# Consistencia de portfolio y dirección de arte de un videojuego completo

## Regla de producción

No aprobar assets por separado sin verlos en un contexto compartido. Un personaje estéticamente bueno puede ser un **mal asset** si tiene escala de píxel, altura, luz, silueta o densidad incompatible con los demás. Antes de ejecutar lotes, crear `templates/style-bible.json` específico del juego y producir **una lámina de calibración** con héroe, criatura, árbol, suelo, pared, prop y efecto de luz.

## Anclas permanentes

| Ancla | Fijar y controlar | Evidencia |
| --- | --- | --- |
| World pixel metric | Unidad de pixel nativo, tile size, nearest-neighbor, vista y zoom | Sprite sobre tile real a 1x |
| Escala de figuras | Altura de héroe y monstruo en píxeles; ancho de puerta, tronco y mobiliario | Siluetas alineadas al suelo |
| Perspectiva | Top-down/3⁄4; profundidad proyectada, topología, cámara y elipses | Test de colisión visual con puertas/escaleras |
| Color script | Paleta maestra, rampas por material y acentos reservados por biome | Contact sheet día/noche + value |
| Jerarquía | Fondo menos contrastado que personajes y objetos interactivos; rutas transitables legibles | Capturas con personaje y UI |
| Outline/cluster | Contorno selectivo o continuo según familia, grosor por resolución, clústeres intencionales | 1x y 4x, sin halo |
| Light rig | Vector de luz pintada, oclusión, emissive/acento y reglas de shader | Comparación diurna/nocturna pixel-aligned |
| Animación | Base de pies estable, acciones etiquetadas, nomenclatura, duración y loop/one-shot | Filmstrip y reproducción real |

## Calibration pack obligatorio antes de escalar producción

1. Sprite héroe `idle_s` y `walk_s` con cuatro poses distinguibles; direcciones N/S/E/W y tabla de proporciones.
2. Un enemigo con una anatomía diferente (preferiblemente cuadrúpedo) y su silueta sobre el mismo suelo.
3. Un tileset de 16 o 32 px, un material seamless en 3×3 y transición de 2 terrenos sobre 5×5.
4. Un árbol modular y un prop de tamaño humano junto a la figura: revisar sombra y oclusión.
5. Un escenario realista de juego con una zona de enfoque, caminar libre, pared/techo, objeto interactivo y contraste de personaje.
6. En `cinematic_pixel`, una escena de día/noche y una cámara en movimiento, verificando **sin jitter** ni iluminación que rompa las rampas.

## Lote de producción (sin deriva)

- Bloquear **1 bible / N assets**, no redecidir paleta y perspectiva para cada ítem.
- Entregar un asset manifest individual con `style_bible_revision`, `palette_revision`, `pixel_metric`, `asset_role` y `qa_contact_sheet`.
- Cada lote de 10 assets produce una lámina comparativa y evaluación de drift: perspectiva, alturas, claves de luz, contorno, densidad, saturación y semántica de colores.
- Rechazar variantes que parecen de otro juego aunque sean llamativas de forma aislada.
- Un sprite IA importado no pasa directo a producción: normalizar paleta, contorno, clusters, proporciones, sombra y cels, más revisión 1x.
- No ampliar la paleta maestra para acomodar cada nuevo modelo generado. Solicitar excepción con causa visual y nueva revisión.

## Cómo decidir entre `snes_hd` y `cinematic_pixel`

`snes_hd`: 16-bit visual con detalle deliberado, colores más discretos y mucha claridad. Los efectos pueden enriquecer el juego, pero no deben hacer parecer borroso el sprite.

`cinematic_pixel`: mayor densidad ambiental, capas de profundidad, lighting/masks externas a Malloy y composición con atmósfera. La riqueza decorativa no debe enterrar al personaje ni permitir que cada tile sea un punto focal.

Una misma producción puede usar SNES-HD para personajes y `cinematic_pixel` para fondos **sólo si una misma bible fija el tamaño de píxel, contraste y lenguaje del material**. Esta mezcla requiere una calibración aprobada, no se permite automáticamente.
