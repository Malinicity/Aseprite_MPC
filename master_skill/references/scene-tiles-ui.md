# Escenas cenitales, autotile y UI en paleta cerrada

Las referencias 4 y 5 (ver `visual-targets.md`) son pixel art de rejilla con una paleta contenida compartida por toda la escena. Este flujo las aborda con tres herramientas y el dibujo SVG de props: la escena se arma desde una definición de terrenos y un mapa de texto, no se pinta pixel a pixel.

## Herramientas

| Herramienta | Para qué |
| --- | --- |
| `autotile_blob47` | Dibuja los 47 tiles de un terreno (textura, borde, sombra, esquinas) y devuelve el índice de tile de cada máscara de vecinos (`lookup` de 256 entradas). Para motores y Tiled. |
| `compose_scene` | Mapa de texto + terrenos + props SVG + decorado disperso, en una paleta cerrada, con capas `ground` y `props`. |
| `make_ui_panel` | Panel con marco (contorno, borde, bisel), tachuelas y rejilla de ranuras opcionales; informa del margen 9-slice. |
| `svg_to_pixel_art` | Para personajes y props grandes con paleta fija (`palette=`). `shade`/`light` añaden banda de sombra y de luz. |

## Lo que enseñó medir la ref 4 (colores y estructura)

Al contar píxeles de la ref 4: el **27 %** es un solo menta, el **16 %** un solo salmón, y el resto son rampas cortas. El estilo es de **campos planos saturados con contornos de color**, no de texturas ruidosas ni de contorno casi negro:

- El suelo es plano con matas escasas (marca `chevron`, una V de 3 px) y manchas muy sutiles (`patch`). Cuanto más ruido, más "de generador".
- El borde de la hierba es un contorno **verde azulado** (`rim`), una banda inferior más oscura (`under`) y una luz clara en el lado de la luz (`lip`); la **sombra sobre la tierra es granate**, no negra ni verde (`shadow`, 2–3 px).
- La tinta casi negra (`#32222e`) se reserva para los props y personajes.
- Paleta total del ejemplo: 44 colores para toda la escena.

## Receta

1. **Paleta primero.** Una rampa por material, con el matiz moviéndose (sombras hacia azul-violeta, luces hacia amarillo); 32 a 48 colores para toda la escena. La ref 5 llega a ≈ 48.
2. **Terrenos.** Cada uno es: `base` + `marks` (formas `dot`, `dash`, `blade`, `tuft`, `clump`, `stroke`, `pebble`: grupos de 1–5 px, nunca ruido; y `patch` / `patch-wide`: manchas grandes de un segundo tono que se pueden solapar y van bajo las marcas pequeñas) con `texture_size` 32 para que no se vea la repetición de la rejilla de 16, `rim` (contorno oscuro fuera, labio medio dentro), `lip` (luz en el borde que mira a la luz), `shadow` (cae sobre lo de abajo), `inset` mayor que `shadow_width`, `rounding` de 3–5 px, `fringe` 1–2 para borde de arbusto.
3. **Capa baja y capa alta.** El `base` llena el mapa; los terrenos de `order` se dibujan encima. Un camino de tierra sobre hierba o hierba sobre tierra son la misma definición con roles cambiados.
4. **Props.** Dos rutas, según el tamaño:
   - **A mano, en rejilla (`map` + `legend` + `foot`)** para todo lo pequeño (barriles, carteles, setas, rocas, tocones, babosas, personajes de 16×24): un carácter por píxel, `.` transparente. Es la ruta que más se acerca al pixel art de las referencias, porque cada píxel es una decisión (contorno, luz a la izquierda, dos o tres tonos por material, un brillo). Medido: un barril de 12×14, un cartel de 16×16 y un héroe de 16×24 dibujados así se leen mejor que sus equivalentes en SVG a ese tamaño.
   - **SVG (`svg`, `width`, `height`, `foot`)** para lo grande y orgánico (copas de árbol, de 48 a 64 px): lóbulos oscuros, cuerpo medio, luz arriba a la izquierda y racimos de destellos; troncos con dos tonos.

   Ejemplo de prop a mano (barril, luz a la izquierda, aros de hierro; `o` contorno, `c b a` madera de claro a oscuro, `q r p` hierro):

   ```
   ..oooooooo..
   .oddddddcbo.
   oddccccccbbo
   oqrrrrrrqppo
   ocbbbbbbbaao
   ```
5. **Colocación exacta y capas.** `placements` pone un prop en un píxel concreto (árboles que cruzan bordes, personajes, cualquier cosa fuera de rejilla); `includes` hace que un terreno cubra también las celdas de otro (la hierba sigue bajo el estanque, sin hueco de tierra). `overlays` dibuja una capa `ui` encima: `panel` (marco con bisel y tachuelas), `slots` (ranuras planas o hundidas), `text` (fuente de píxeles de 4×5, A-Z 0-9 - : . / + !) y `sprite` (iconos y retratos dibujados a mano).
6. **Decorado.** `decor` reparte matas, flores, piedras por densidad (determinista): es lo que da vida al suelo.
7. **Mira siempre.** `render_preview` y `compare_with_reference` a la misma escala que la referencia; luego retoca a mano la capa que haga falta.

## Límites medidos (honestidad)

- Contra la ref 4 a la misma escala, la escena montada (suelo plano con contornos de color, props y personajes a mano, ogros, panel de inventario con texto, iconos y retrato) está en la misma liga y se lee como escena de juego. Por debajo de la referencia: densidad (más follaje y props), copas con racimos de destellos más ricos, personajes y monstruos más grandes y animados, UI con pips y flechas, retratos de varias caras. Estimación visual propia: en torno a tres cuartos del nivel; no es una medida.
- Un personaje de 16×24 px dibujado a mano sirve de peón en la escena; los protagonistas de las refs 1 y 3 siguen pendientes.
- Todo se informa como `TECHNICAL_PASS`; `ART_APPROVED` solo lo da una revisión humana lado a lado.
