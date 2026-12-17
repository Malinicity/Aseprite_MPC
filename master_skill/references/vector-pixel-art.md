# Vector a pixel art: dibujar con formas y reducir a una rejilla real

Para sujetos con detalle (personaje completo, monstruo, prop con volumen) dibujar píxel a píxel o con fórmulas da figuras rígidas y planas. El medio donde Claude dibuja mejor son las **formas vectoriales** (curvas, solapes, sombras recortadas), así que el flujo es: dibujar en SVG, reducir a píxeles con herramientas, retocar a mano, comparar con la referencia.

Estado que da este flujo: `TECHNICAL_PASS` como máximo. `ART_APPROVED` solo con revisión humana (ver `visual-targets.md`).

## Herramientas

| Herramienta | Para qué |
| --- | --- |
| `svg_to_pixel_art` | SVG a `.aseprite` por capas: paleta compartida (derivada o fija), voto por píxel, limpieza, contorno. |
| `image_to_pixel_art` | Lo mismo para un PNG/JPG que ya está en el workspace. |
| `compare_with_reference` | Sprite y referencia lado a lado a la misma altura (vecino más cercano). Muestra, no juzga. |
| `render_preview(views=[color,value,silhouette])` | Mirar el resultado. |
| `get_pixels(format="map")` y `draw_pixel_map` | Retoque píxel a píxel de caras, manos y brillos. |

## Flujo

1. Elegir el tamaño final **antes** de dibujar (tabla abajo) y usar un `viewBox` con esa misma proporción.
2. Dibujar el sujeto en SVG, con grupos `<g id="layer-cuerpo">`, `<g id="layer-arma">`... de abajo a arriba. Cada grupo será una capa de Aseprite; los degradados y recortes de `<defs>` se comparten.
3. `svg_to_pixel_art`. Con el mismo dibujo y la misma `seed` el resultado es idéntico.
4. `render_preview` con las tres vistas y `compare_with_reference` contra la referencia, un sujeto cada vez (`reference_box`).
5. Corregir **en el SVG** lo estructural (proporciones, formas, matices) y repetir con `overwrite=True`. Retocar a mano solo lo que la reducción no puede decidir: ojos, dedos, brillos.
6. Si es un set, fijar `palette` para que todos los assets compartan colores.

## Tamaño mínimo (medido)

| Altura final | Resultado medido |
| --- | --- |
| 32–50 px | Falla: la cara se funde con el contorno. Solo props e iconos. |
| ≈ 75 px de alto, personaje chibi | La cara se lee; faltan manos con dedos y poses con peso. |
| 64–72 px, monstruo | Cara, colmillos, pectorales, cinturón y arma se leen. |

Regla: una cara o una mano se decide píxel a píxel; por debajo de ≈ 48 px de alto hay que rehacerla a mano. La herramienta avisa.

## Cómo dibujar para que sobreviva a la reducción

- **Contornos finos o ninguno.** Un trazo más grueso que un píxel de salida se come las formas pequeñas que encierra. El contorno exterior lo pone `outline="outer"`, teñido con el color del borde que toca (no negro plano).
- **Sombras como formas planas** (lado iluminado, lado en sombra, sombra de núcleo), no degradados: con paleta pequeña los degradados se vuelven bandas ruidosas.
- **Matiz que cambia con la luz.** Sombras hacia azul o violeta, luces hacia amarillo o verde claro. Fue lo que más distinguió la referencia de un ogro dibujado de un solo tono verde.
- **Dejar aire** entre las partes que deben leerse separadas (brazo y torso, garrote y cuerpo).
- **Margen** de ≈ 1/50 del lienzo para el contorno; si el contorno se sale, la herramienta lo avisa.
- Ojos y brillos pequeños: usar un color muy distinto del entorno (el parámetro `detail` los protege del voto por mayoría), de al menos 2 px de salida.

## Qué no admite el SVG

Texto, imágenes incrustadas, scripts, animación, doctype o entidades, y cualquier enlace que no sea un `#id` interno. Se rechaza antes de interpretarlo.

## Límites

Lienzo 4–256 px por lado, hasta 64 colores, `supersample` 1–16 con tope de 6 millones de píxeles de origen, SVG de hasta 1.000.000 de caracteres, 16 capas.

## Honestidad

La prueba con el ogro de 72 px contra la ref 2 mostró una estructura comparable y una cara legible, pero **sin igualar la referencia**: le faltaba variación de matiz y textura interna. Medir colores o contorno no sustituye mirar los dos juntos.
