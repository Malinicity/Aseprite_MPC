# Dirección de arte: reglas compartidas

## Art bible antes de la segunda pieza

Fijar: pixel grid, `pixels_per_unit` conceptual, proporciones de avatar, ancho de líneas, escala de tiles, paletas por bioma, contraste de gameplay, ley de luz y tratamiento de materiales. Mantener un **calibration board** con un personaje, un enemigo, árbol, edificio y un segmento de suelo en el contexto de juego.

## Lectura profesional

1. Silueta separable del fondo a tamaño de juego. Fijar ancla de pies (foot pivot) constante por dirección. Una figura grande pero ilegible sigue siendo ilegible.
2. Grandes masas antes del detalle. Contrastes mayores en avatar, enemigos peligrosos e interactuables; secundario más suave.
3. Clusters coherentes: cada grupo de píxeles expresa plano, curvatura, luz o material. Evitar pixel noise, banding (filas paralelas de contorno y sombra), staircase inconsistente, pillow shading.
4. Hue shift sutil y contextual en rampas; sombras más frías no es dogma, depende de luz ambiental. Seleccionar highlight principal, rebote secundario raro y AO de contacto.
5. Dithering sólo para material, gradiente muy restringido o intención; evitar Bayer indiscriminado sobre caras y sprites pequeños.
6. Outline selectivo: borde contra fondo oscuro puede aclarar, borde en zona sombreada puede oscurecer. No dibujar halos blancos uniformes por transparencia o resize.
7. Animación: movimiento con causas físicas, duración por frame, pies pegados al piso en contactos, volumen/pelvis constantes, squash anticipatorio limitado y FX con lectura temporal.
8. Entorno: microdetalle concentrado cerca de puntos de interés; zonas transitables tranquilas. Evitar cada tile como mini-ilustración vistosa.

## Escalas orientativas (se deben calibrar en viewport real)

- Tiles: 16 o 32 px por celda. 16 favorece reutilización; 32 permite más material e irregularidad.
- Avatares top-down: 40×56, 48×64 o 64×96 como hipótesis de prototipo; 128px sólo para detalle que sobreviva al zoom final.
- Enemigos grandes: 64–192 px según función y ocupación de pantalla.
- Fondo/props: piezas modulares sobre grid, pueden sobresalir visualmente de su colisión.
- Ilustración panorámica puede usar más pixels, pero mantener grilla de detalle y grosor de outlines consistente con gameplay.

## Proceso de revisión

Revisar en cuatro condiciones: color 1x, escala 2x nearest, escala de edición 8x y grayscale. Revisar contra fondo claro y oscuro, junto a personaje calibrador y en animación a velocidad real. Guardar primera impresión textual antes de analizar qué se pretendió dibujar.

## Restricciones de propiedad intelectual

Las obras comerciales sirven como investigación formal; NO reproducir personajes, layouts distintivos, escenas identificables ni sprites. Diseñar un lenguaje propio para Arhalies. El arte de referencias sólo debe almacenarse si tiene licencia adecuada o si el usuario autorizó su uso.
