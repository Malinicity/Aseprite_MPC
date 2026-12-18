# Personajes y monstruos: piezas a píxel, o formas vectoriales para lo grande

La primera decisión es el **tamaño final**, medido en la referencia, y de él sale la ruta.

Estado que da cualquiera de las dos: `TECHNICAL_PASS` como máximo. `ART_APPROVED` solo con revisión humana (ver `visual-targets.md`).

## Medir antes de dibujar

Una imagen de referencia casi nunca está a 1×. Buscar el periodo de la rejilla (el paso con el que se repiten los bordes) y dividir. Medido en las referencias del proyecto:

| Referencia | Paso de rejilla | Tamaño nativo del sujeto |
| --- | --- | --- |
| Chibi en 5 vistas | ≈ 5 px | ≈ 25 × 40 |
| Monstruos (golem, ogro, dragón, caballero, raptor, serpiente) | 3,5–4 px | de 28 × 28 a 49 × 45 |
| Hoja de variaciones chibi | ≈ 2 px | ≈ 20 × 34 |

Dibujar al doble de tamaño fue la causa principal de que los monstruos parecieran dibujo vectorial y no pixel art, aunque las proporciones estuvieran bien.

## Ruta A: `compose_sprite_parts` (20 a 96 px)

Cada píxel se elige y cada masa se cierra con su propia línea de 1 px. Se trabaja al tamaño final.

1. Una pieza por masa, de atrás hacia delante: miembros lejanos, torso, miembros cercanos, cabeza, arma. La línea que cada pieza dibuja sobre las de debajo es lo que separa el brazo del pecho.
2. `rows` para las masas (mapa de caracteres), `line` para huesos, hojas y correas, `dots` para ojos, dientes, garras, grietas y brillos.
3. Aire entre las piernas, bajo los brazos y entre ala y cabeza. Una silueta sin huecos se lee como un bulto (fue el fallo del primer dragón).
4. Dentro de cada pieza, 3 a 5 tonos de una rampa con cambio de matiz: luz arriba a la izquierda, banda oscura abajo a la derecha, un brillo de 2 a 4 px.
5. Silueta y rasgos grandes: ojos de 2 × 4 en un chibi, dientes de 1–2 px, garras que sobresalen.
6. `name` en las piezas que se van a animar (cada nombre seguido es una capa).
7. Mirar con `render_preview`, mover filas o piezas, repetir con `overwrite=True`.

Para una hoja de variaciones: una cabeza, un cuerpo y varios peinados y adornos como mapas aparte; cambiar la paleta da otro personaje sin redibujar.

## Ruta B: SVG y reducción (más de 64 px: jefes, retratos, props grandes)

1. Dibujar en SVG con grupos `<g id="layer-cuerpo">`... de abajo a arriba, un grupo por masa.
2. `svg_to_pixel_art`. `volume` con `volume_style="cel"` pinta bandas duras de sombra y luz por capa; `outline="parts"` añade la línea entre masas; las capas `detail...` quedan como se dibujaron y las `flat...` sin volumen. `max_colors` limita la paleta.
3. `render_preview` y `compare_with_reference`, un sujeto cada vez (`reference_box`).
4. Corregir en el SVG lo estructural y retocar a mano ojos, dedos y brillos con `get_pixels(format="map")` y `draw_pixel_map`.

`image_to_pixel_art` hace la misma reducción con un PNG/JPG del workspace.

`volume_style="round"` (degradado redondeado) da aspecto de globo de plástico a tamaños pequeños; usar `cel`.

## Qué no admite el SVG

Texto, imágenes incrustadas, scripts, animación, doctype o entidades, y cualquier enlace que no sea un `#id` interno. Se rechaza antes de interpretarlo.

## Límites

Lienzo 4–256 px por lado, hasta 64 colores. Ruta A: hasta 500 piezas. Ruta B: `supersample` 1–16 con tope de 6 millones de píxeles de origen, SVG de hasta 1.000.000 de caracteres, 64 capas.

## Honestidad

Comparar siempre a la misma escala de píxel (los dos ampliados el mismo número de veces) y de uno en uno: en una hoja pequeña se escapan los fallos. Medir colores o contorno no sustituye mirar los dos juntos.
