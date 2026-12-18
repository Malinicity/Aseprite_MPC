# Escenas cenitales, autotile y UI en paleta cerrada

Las referencias 4 y 5 (ver `visual-targets.md`) son pixel art de rejilla con una paleta contenida compartida por toda la escena. Este flujo las aborda con tres herramientas y el dibujo SVG de props: la escena se arma desde una definición de terrenos y un mapa de texto, no se pinta pixel a pixel.

## Herramientas

| Herramienta | Para qué |
| --- | --- |
| `autotile_blob47` | Dibuja los 47 tiles de un terreno (textura, borde, sombra, esquinas) y devuelve el índice de tile de cada máscara de vecinos (`lookup` de 256 entradas). Para motores y Tiled. |
| `compose_scene` | Mapa de texto + terrenos + props SVG + decorado disperso, en una paleta cerrada, con capas `ground` y `props`. |
| `make_ui_panel` | Panel con marco (contorno, borde, bisel), tachuelas y rejilla de ranuras opcionales; informa del margen 9-slice. |
| `svg_to_pixel_art` | Para personajes y props grandes con paleta fija (`palette=`). `shade`/`light` añaden banda de sombra y de luz. |

## Receta

1. **Paleta primero.** Una rampa por material, con el matiz moviéndose (sombras hacia azul-violeta, luces hacia amarillo); 32 a 48 colores para toda la escena. La ref 5 llega a ≈ 48.
2. **Terrenos.** Cada uno es: `base` + `marks` (puntos, trazos, matas: grupos de 1–3 px, nunca ruido), `rim` (contorno oscuro fuera, labio medio dentro), `lip` (luz en el borde que mira a la luz), `shadow` (cae sobre lo de abajo), `inset` mayor que `shadow_width`, `rounding` de 3–5 px, `fringe` 1–2 para borde de arbusto.
3. **Capa baja y capa alta.** El `base` llena el mapa; los terrenos de `order` se dibujan encima. Un camino de tierra sobre hierba o hierba sobre tierra son la misma definición con roles cambiados.
4. **Props.** SVG pequeño por prop, con `foot` en el pie. Copas de árbol: lóbulos oscuros, cuerpo medio, luz arriba a la izquierda y racimos de destellos; troncos con dos tonos. Entre 8 y 64 px.
5. **Decorado.** `decor` reparte matas, flores, piedras por densidad (determinista): es lo que da vida al suelo.
6. **Mira siempre.** `render_preview` y `compare_with_reference` a la misma escala que la referencia; luego retoca a mano la capa que haga falta.

## Límites medidos (honestidad)

- Contra la ref 4 a la misma escala, la escena montada es de la misma familia y se lee bien, pero con mucha menos densidad y riqueza (≈ la mitad de su nivel): faltan variantes de suelo, más props con carácter, UI ornamentada, retratos.
- Un personaje de 14×20 px dibujado en SVG sirve de peón en la escena, no de protagonista.
- Todo se informa como `TECHNICAL_PASS`; `ART_APPROVED` solo lo da una revisión humana lado a lado.
