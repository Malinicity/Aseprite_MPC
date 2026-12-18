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

## Escenas con ambiente

Lo que más cambia una escena en `compose_scene`:

1. **Objetos con `parts` y `materials`** (árboles, ruinas, rocas, héroes), no SVG.
2. **`lighting`**: un `ambient` frío (por ejemplo `#7f93c8`) y pocas luces cálidas junto a los personajes; una segunda luz tenue de otro color donde esté el misterio.
3. **`palette: []`** cuando hay `lighting`: la herramienta elige hasta 64 colores de la imagen ya iluminada. Una paleta pensada para el día vuelve marrón el pasto iluminado.
4. Textura de suelo de 48 a 64 px (`texture_size`), para que no se vea la repetición, con marcas cercanas en tono a la base.
5. Marco oscuro de árboles arriba y en las esquinas, claro vacío en el centro.

Un pino: de 6 pisos de ramas pintados de abajo arriba, cada uno un `poly` con borde dentado, plano `shift` +1 a la izquierda y -1 a la derecha, sombra del piso de encima y `grain` con motivos cortos en diagonal.

**Punto de partida obligado para un bioma**: `templates/scene-forest-night.json` (bosque) o `templates/scene-desert-altar.json` (desierto). Son llamadas completas a `compose_scene`; solo falta `output`. Cambiar mapa, colocación y colores.

Objetos ya terminados: `{"kit": "ancient-tree"}`; `materials` los recolorea (mismas claves) y `shade` los oscurece para el primer plano. La lista está en la descripción de `compose_scene`. Para un objeto nuevo, tomar como medida el detalle de los del kit. Los avisos de `warnings` (partes planas, escena sin bruma, variación o sombras) se corrigen antes de entregar.

**Nivel de detalle del escenario.** Cada objeto con `surface` (`needles` en pinos, `leaves` en matas, `stone` en sillares, `bark` en troncos):

- Pino: ramas sueltas con `limb` y `needles`, de abajo arriba y de los lados al centro, no pisos enteros de un solo polígono.
- Muro y pozo: un polígono por sillar, con tono propio.
- Suelo: marcas con `map` y `legend` (losas, hojas secas, piedras hundidas, ondas de arena), no solo puntos.
- `lighting.cast` para la sombra de cada objeto; `flat: true` para lo que está tumbado en el suelo.
- Profundidad: `haze` en las filas de atrás, un desnivel (talud, muralla) que separe fondo y claro, y siluetas oscuras recortadas en las esquinas de delante.
- Suelo: `drift` para que no se lea como una lámina, caminos de losas puestas una a una y hierba en grupos junto a bordes y raíces, no repartida al azar.
- Arquitectura única: un muro se dibuja entero, con torre, puerta, ventanas y reboco liso, no como un módulo repetido.
- Una pieza grande que dé escala (árbol antiguo, torre, altar).
- El objeto principal se ve entero: nada que lo corte por delante ni se pegue a su borde. Los adornos van a los lados.

Si el motor pone la luz (Light2D en Godot), generar la misma escena sin `lighting`.
