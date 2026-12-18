# Personajes y monstruos para RPG

Cómo producir un reparto completo (razas, géneros, clases, monstruos) que se lea como pixel art de juego. Estado máximo sin revisión humana: `TECHNICAL_PASS`.

## Personajes: empezar por el kit

`make_rpg_character` da un personaje original, en capas, listo para retocar.

| Opción | Valores |
| --- | --- |
| `proportions` | `chibi` (unas 2 cabezas, lienzo 40 × 52), `tall` (unas 3,5 cabezas, lienzo 48 × 68) |
| `race` | `human`, `elf`, `dwarf`, `orc`, `halfling`, `catfolk` |
| `gender` | `male`, `female` |
| `role` | `warrior`, `mage`, `rogue`, `ranger`, `cleric`, `villager` |
| `view` | `front`, `side` (mira a la derecha; voltear para la izquierda), `back` |
| `hair` | `short`, `long`, `ponytail`, `spiky`, `curly`, `bald` |
| `hair_color`, `skin`, `cloth`, `eyes`, `beard` | rampas con nombre; vacío usa lo habitual de la raza o clase |

Reglas para un juego:

- Elegir una sola proporción para todo el juego.
- Un personaje son las mismas opciones con las tres vistas; anotar las opciones en el brief para poder regenerarlo.
- Para aldeanos y enemigos humanoides, variar raza, peinado, colores y clase antes de dibujar algo nuevo.

Qué cambia cada opción (y por tanto lo que debe respetar una pieza añadida a mano):

| Raza | Silueta |
| --- | --- |
| Humano | referencia |
| Elfo | más alto, hombros estrechos, orejas largas |
| Enano | bajo y ancho, piernas cortas, barba (hombre) o trenzas (mujer) |
| Orco | ancho, orejas en punta, colmillos, ceño |
| Mediano | el más bajo, pies descalzos grandes, pelo rizado |
| Felino | orejas arriba, cola, hocico claro |

El género cambia hombros, cintura, caída de la ropa, ojos o mejillas y peinado por defecto. No cambiar solo el color del pelo para distinguir dos personajes: cambiar silueta.

### Animados

`animate=True` escribe el personaje con las etiquetas `idle` (5 cuadros: respira y parpadea) y `walk` (6 cuadros de 120 ms: pies y brazos alternados), empezando por la misma figura. Hacer las tres vistas para un personaje que camina en cuatro direcciones; la izquierda es la de lado volteada. Con `include_parts=True` devuelve además `animations`, que se puede editar y pasar a `compose_sprite_parts`. De lado, el arco y la maza quedan por debajo de los ojos.

## Ir más allá del kit

`include_parts=True` devuelve `parts`, `parts_palette` e `ink`. Editar la lista (quitar, mover o añadir piezas) y pasarla a `compose_sprite_parts` con el mismo lienzo.

- **Otra raza**: partir de la más parecida; añadir cuernos, alas o cola como piezas nuevas delante o detrás; cambiar `skin` en la paleta (`s` base, `S` sombra).
- **Otra armadura o arma**: sustituir las piezas con `name` `armour` o `weapon`.
- **Seña propia** (cicatriz, parche, joya, capa rota): `dots` o `rows` pequeños al final de la lista.

## Héroes de unos 34 px con acabado premium

Cuando el personaje importa (protagonistas), no usar el kit: dibujarlo con `compose_sprite_parts` y estas tres opciones.

```json
{"materials": {"abcde": "#7a5034", "fghi": "#46667a"}, "outline_style": "material", "contact_shadow": true}
```

- **`materials`**: letras de oscuro a claro y un color base; la herramienta saca la rampa (sombra fría, luz cálida). Una lista de colores la fija a mano. Cambiar el color base recolorea al personaje.
- **`outline_style: "material"`**: línea teñida arriba y a la izquierda, tinta abajo y a la derecha.
- **`contact_shadow`**: un tono menos justo debajo de cada pieza que tapa a otra.

Orden que funciona:

1. Una frase de silueta y pose por personaje, y **un gesto propio**: palma abierta, mano en la cadera, plano bajo el brazo. Nunca los dos brazos colgando.
2. Cabeza de 16 × 13 con puntas que rompan el borde y al menos una raya o mechón; entradas, moño o melena distintos en cada uno.
3. Torso de 10 px y unas 12 filas, con abertura de ropa, correa en diagonal, cinturón con un punto de oro y faldón abierto.
4. Usar los dos tonos más oscuros en casi la mitad de la figura; el claro, solo arriba a la izquierda.
5. Calzado distinto por personaje (botas, vendas, zapato con hebilla).
6. Pelo y tela: dibujar dónde cae la luz y pasar `strands` para agruparla en mechones o pliegues. Pelo: `{"on": "c", "from": [7, -1], "width": 2, "depth": 2}` con el origen en la coronilla. Falda o túnica: origen unos 14 px por encima de la cintura y `width` 1. **Nunca damero**: alternar tonos píxel a píxel parece tejido de punto, y `stats.finish.woven` lo avisa.
7. Leer `stats.finish`, corregir lo que señale y mirar la figura ampliada. Si la cifra mejora y el dibujo empeora, manda el dibujo.

## Monstruos: piezas a mano

No hay kit: cada criatura es una silueta propia. Tamaños a este nivel: unos 47 × 43 (serpiente), 55 × 51 (golem), 68 × 54 (ogro con maza). Ejemplo completo y listo para componer: `templates/monster-parts-example.json`.

Usar `compose_sprite_parts` con **`keyline=True`**.

**Ejemplos terminados y animados** (llamadas completas a `compose_sprite_parts`): `templates/monster-stone-golem.json`, `templates/monster-root-wolf.json`, `templates/monster-glass-scorpion.json`; personajes en `templates/character-side-walk.json` y `templates/character-front-idle.json`. Leer el más parecido antes de dibujar uno nuevo e igualar su densidad.

**Que no desentonen junto a los personajes.** Un polígono grande con dos o tres tonos planos se ve inacabado al lado de una figura trabajada píxel a píxel:

- `surface` en todas las masas: `stone` (golem), `bark` (raíces, madera), `crystal` (vidrio, hielo), `smooth` (máscara, hueso). `contrast` 110 a 130 y la tecla media de la rampa.
- Muchas piezas pequeñas en vez de una grande: de 35 a 60 por monstruo. Brazos, raíces y colas con `limb` y `widths` que afinan.
- Cara, ojos, dientes y runas, a mano con `rows`, `line` y `dots`.
- Comparar siempre en la misma imagen y a la misma escala con un personaje ya aprobado antes de darlo por bueno.
- En animación, `lean` para patas, mangas y colas: la parte de arriba queda fija.

### Lo que separa un monstruo de juego de un muñeco

| Hacer | No hacer |
| --- | --- |
| Negro solo alrededor de la figura y en solapes profundos (cabeza, extremidad delantera) | Una línea negra alrededor de cada bloque: parece un juguete articulado |
| Separaciones internas en el tono oscuro del mismo material (`outline: "1"`) | La misma línea en todo |
| Una sola luz para toda la figura: cabeza y hombros claros; piernas y miembros lejanos un tono más oscuros | El mismo brillo repetido en cada pieza |
| Colores apagados, rampa de 5 o 6 tonos con cambio de matiz | Colores puros y saturados |
| Planos de luz grandes con `planes`, luego `grain` para piedra, piel o escamas | Degradados suaves o superficies lisas |
| Masas que se solapan y encajan | Cuentas o salchichas en fila |

### Que no parezca un hombre disfrazado

Brazos hasta el suelo, cabeza hundida entre los hombros, cintura partida o estrecha, y algo que un cuerpo no puede hacer (piezas sueltas, un hueco con luz). Con `materials`, los planos llevan `shift` en vez de color: +1 a la izquierda, -1 a la derecha, -2 en las juntas, +2 en el canto que recibe la luz.

### Orden de trabajo

1. Escribir en una frase la silueta: la forma grande, las dos partes que sobresalen y el color dominante.
2. Masas como polígonos (`poly`), de atrás hacia delante: cola o ala lejana, miembros lejanos, torso, miembros cercanos, cuello, cabeza.
3. En cada masa, `planes`: la luz arriba a la izquierda (2 o 3 tonos anidados) y una banda oscura abajo. Los planos nunca salen de la pieza.
4. `grain` en cada material: un punto del tono vecino cada 8 a 12 píxeles. Lista de `grain` con `on` para que cada tono reciba su vecino.
5. **Cabeza clara**: ojo de 3 × 2 con pupila y brillo bajo una ceja oscura, boca abierta con dientes de 1 × 2.
6. Vientre o garganta en otro material, con placas marcadas por líneas cada 3 o 4 píxeles.
7. Detalle al final con `dots` y `rows`: garras, grietas con labio claro, musgo, hebillas, fuego (sin línea).
8. Aire entre las patas y bajo los brazos. Alas: membrana grande con bordes festoneados y huesos, no palos.

### Criaturas grandes y pesadas

- **Medir el ancho, no solo el alto.** Un golem de este nivel ronda 46 × 47 y un ogro 43 × 56; pasarse de ancho lo convierte en un montón de bolas.
- **Silueta en V y aire**: hombros anchos, cintura estrecha y un hueco visible entre cada brazo y la cintura, y entre las piernas.
- **Encorvado**: hombro, joroba y brazo son una sola masa por lado, del lomo a la muñeca; el codo es un pliegue en tono oscuro, no un corte negro. La cabeza se dibuja delante y asoma por encima de la joroba.
- **Roca**: bloques angulosos con la cara superior clara y la inferior oscura, grietas con labio claro, una segunda piedra más cálida en las zonas bajas y rocas pequeñas que unen hombro y cabeza.
- Mitades espejadas ahorran trabajo; romper la simetría con la cabeza desplazada, un brazo más bajo, musgo, grietas y el arma.

### Girar un monstruo a 3/4

Partir de la versión de frente y cambiar, hacia el lado al que mira (aquí, la derecha):

- **Lado cercano** (el opuesto a la mirada): brazo, hombro, pierna y pecho enteros, claros y dibujados encima.
- **Lado lejano**: las mismas piezas más estrechas (unos dos tercios), un tono más oscuras, dibujadas primero para que el torso las tape en parte.
- **Cabeza** desplazada hacia donde mira, con una franja lateral oscura en el lado cercano, los rasgos corridos, la nariz saliendo del centro y solo la oreja cercana a la vista.
- **Pies** a distinta altura: el cercano más bajo y adelantado, los dos apuntando hacia la mirada.
- El centro del cuerpo (corazón, hebilla, esternón) se corre hacia el lado lejano.
- Guardar la versión de frente aparte: sirve como otra vista.

### Últimos ajustes antes de dar por buena una criatura pesada

- **Luz en las caras de arriba**: subir un tono la parte superior de cabeza, hombros, pecho, brazos y puños. Sin eso la piedra se ve apagada y los bloques no se separan.
- **Ancho**: si sobra, acercar los brazos al pecho y bajar los hombros antes que encoger toda la figura.
- **El arma no ensancha la silueta**: cruzarla por delante de las caderas, con el pomo asomando tras la mano cercana, en vez de apoyarla a un costado.

## Animar un monstruo

Las mismas piezas, movidas por grupo: `compose_sprite_parts(..., animations={"idle": [...], "walk": [...]})`. Cada cuadro es `{"move": {grupo: [dx, dy]}, "hide": [grupo], "duration": ms}`; `{}` es la figura aprobada. Las piezas se mueven rígidas, así que el grano no parpadea. Sale un `.aseprite` con una etiqueta por animación. `play_once=["ataque"]` marca las que se ejecutan una vez y paran; las demás se repiten. En una acción, el efecto (estela, destello) es una pieza más, oculta con `hide` en todos los cuadros menos el suyo: 2 o 3 cuadros cortos (60 a 90 ms) entre una preparación y una recuperación más largas (110 a 160 ms). Dar margen al lienzo para el gesto y el efecto.

- **Preparar las piezas**: un `name` por cada cosa que se mueve (muslo, canilla, pie, antebrazo, cabeza) y también en ojos, grietas y musgo, o no acompañan a su masa.
- **Reposo** (4 o 5 cuadros, 180 a 260 ms): primero baja 1 px el pecho, después cabeza y brazos; las piernas quietas.
- **Caminata** (8 cuadros, 130 ms): el pie cae adelante (+3), se desliza atrás (-2) y vuelve levantado (hasta 3 px); el otro pie va 4 cuadros corrido. La canilla sigue al pie en parte y el muslo menos. El cuerpo baja 1 px en los apoyos, los brazos van contra las piernas y la cabeza puede llegar un cuadro tarde.
- **Gestos**: un parpadeo necesita una pieza de párpados escondida en los demás cuadros; un brillo (brasa, gema) es una pieza que solo se muestra en algunos.
- **Lienzo**: dejar 2 px libres a cada lado para brazos y pies; `clipped` debe quedar en cero.
- **Arma que cruza las dos manos**: arma, manos y brazos se mueven juntos, o se separan.

Según el cuerpo:

- **Sin patas** (serpiente): en `walk`, una onda que corre de la cabeza a la cola (cabeza hasta 2 px; cuello, anillos y cola 1 o 2 cuadros tarde cada uno). La lengua asoma solo en algunos cuadros.
- **Alas**: aleteo de 1 o 2 px, las dos a la vez, también en reposo.
- **De perfil que corre** (raptor): zancada de +3 a -2 y 90 ms; la cola va contra el cuerpo y la mandíbula puede abrirse en el reposo.
- **Parpadeo**: si los ojos están pintados encima de la piel basta esconderlos, pero mirar el cuadro ampliado: casi siempre hace falta una raya de pestaña o la cara queda sin ojos.

Mirar cada etiqueta con `export_tag_gif` y los cuadros en fila antes de entregar.

## Revisión antes de entregar

- [ ] `clipped` en cero y todo dentro del lienzo
- [ ] Silueta reconocible en negro (`render_preview(views=["silhouette"])`)
- [ ] Se distingue de los demás del reparto por forma, no solo por color
- [ ] Ojos y rasgos legibles a 1×
- [ ] Visto ampliado junto a una referencia a la misma escala de píxel, de uno en uno

## Límites actuales

El kit no tiene vistas en 3/4 ni más clases que las seis, las poses son casi simétricas y solo anima reposo y caminata. No hay rotación ni deformación de piezas: un ataque, un golpe recibido o un giro necesita cuadros redibujados.
