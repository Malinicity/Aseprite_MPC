# Objetivos visuales: el nivel de calidad que el MCP debe alcanzar

Cinco imágenes de referencia fijan el listón. Están guardadas **solo en local** (`Aseprite_MCP_arte/referencias/`, fuera del repo, porque son obras de terceros); este documento las describe con palabras propias y con las cifras que se midieron. Son referencias de **nivel y estilo**, nunca plantillas para calcar: el skill no copia diseños ni composiciones (`SKILL.md`, Originalidad).

## Qué son y qué mide cada una

| Ref | Contenido | Medido |
| --- | --- | --- |
| 1 | Hoja de 5 vistas de un personaje chibi (3/4 delantera, trasera, 3/4, perfil, 3/4 trasera) | Rejilla de paso ≈ 5 px: **≈ 25×40 px** nativos, cabeza ≈ la mitad de la altura (≈ 2 cabezas) |
| 2 | Seis monstruos y héroe (golem, ogro, dragón, caballero, dinosaurio, serpiente), cel-shaded | Rejilla de paso 3,5–4 px: **de 28×28 a 49×45 px** nativos (golem 39×45, ogro 37×49, dragón 41×40, caballero 49×44, dinosaurio 42×42, serpiente 28×28) |
| 3 | Hoja de variaciones de personaje chibi: mismo cuerpo, distinto pelo, color y armas | Paso ≈ 2 px, personajes de **≈ 20×34 px** |
| 4 | Escena RPG cenital con UI (inventario, retratos, estadísticas) | **Pixel art real a 2×: 320×192 nativos, ≈ 53 colores**, tiles de 16×16 |
| 5 | Ilustración de ciudad con castillo, estilo 16 bits detallado | **Pixel art real a 2×: 432×712 nativos, ≈ 48 colores en total**, con tramado en cielos y tejados |

Las refs 1–3 parecen producidas por generación de imágenes (una lleva marca de agua de un generador) y no por un artista sobre una rejilla; las refs 4–5 sí son pixel art de rejilla. Se toman como objetivo de estilo y de nivel, no como prueba de un método de producción.

## Referencia de catálogo: Epic RPG World Collection (RafaelMatos)

Es el tipo de contenido que el MCP debe poder producir en conjunto, no una imagen suelta. Lo que la página oficial (itch.io) afirma, sin añadir nada: **tiles de 32×32** (etiqueta "32x32"), vista cenital, y **14 packs temáticos** (Grass Land 1 y 2, Village, Highlands, Desert, Ancient Ruins, Cemetery, Crypt, Sewers, Old Prison, Depths of the Mountain, Volcano, Sea Adventures, más versión para Godot). Cada pack trae **props animados** (hogueras, cofres, puertas, trampas), **terrenos y muros de hasta 3 tiles de alto con transiciones ya hechas y autotiles (Tiled)**, **edificios modulares** (25+ en Village), **personajes y monstruos propios del bioma**, y **UI** (100+ elementos, cajas 9-slice). Los personajes y monstruos tienen **2 direcciones laterales** (no 4). Declara que no se usó IA generativa; no publica paleta, iluminación, número de frames ni formato Aseprite, así que esos datos no se asumen.

Qué implica para el MCP: la unidad de producción es el **pack por bioma** (tileset con autotile + props + 3–4 monstruos + NPC + UI), con tile de 32×32 (y 16×16 para el estilo de las refs 4–5). Un personaje de vista lateral con 2 direcciones ya cubre ese estándar; las 4 vistas del sistema chibi lo superan.

## Objetivo de juego completo: Little Witch in the Woods (2026-12-18)

El usuario pidió que los gráficos, assets y arte del MCP salgan así (Sunny Side Up, Steam 1594940). Se toma como estilo y nivel; no se copian su protagonista, criaturas ni mapas.

Medido sobre las capturas oficiales de la tienda (1920×1080):

| Elemento | Tamaño nativo | Cómo está hecho |
| --- | --- | --- |
| Pantalla | **480×270**, ampliada ×4 (rejilla exacta) | ≈ 39 colores cubren el 95 % de una pantalla de bosque |
| Personaje en el mapa | ≈ 25×33 | cabeza y sombrero ≈ 20 de 33 filas; ojos de 1 px, rubor 2×1; sombra elíptica suave; sin contorno negro uniforme |
| Retrato de diálogo | ≈ 115×125 | anime, sombreado cel con cambio de matiz, contorno oscuro, sin tramado; atenuado quien no habla |
| Copa de árbol | ≈ 75×65 | racimos de marcas de hoja en 4–5 tonos, luz arriba a la izquierda, borde festoneado con línea teñida de 1 px; árboles vecinos cambian de matiz (amarillo verdoso / azul verdoso) |
| Casa | ≈ 100×130 | contorno marrón, 3–4 tonos, sombra de contacto |
| Cartel / arbusto | ≈ 20×36 / 25×25 | igual que la casa |
| Suelo | no aplica | base plana, manchas más oscuras, marcas pequeñas; camino de arena de borde irregular **sin contorno ni labio**; hierba alta como frondas curvas sobre una mancha |
| UI | no aplica | paneles de pergamino con borde de 2 px y tipografía de píxel |

Paleta leída en el bosque (orientativa): suelo `#77c184` / sombra `#6aaf7f`, arena `#e9d891` / `#dcc785`; copas `#84b271 #699a6d #4c7c62 #38564d #65a979`; corteza `#907146 #7f5834 #53402e`.

Receta con el MCP (`compose_sprite_parts`): `grain` con `rows` estampa racimos enteros de hojas, frondas o piedritas, sin cortarlos ni juntarlos (`{"rows": [".AAA.", "AAAAA", "A.A.A"], "every": 26, "on": ["B"]}`); la copa es de 4 polígonos festoneados, cada uno con su plano de luz y de sombra y 2 o 3 motivos distintos; el suelo lleva `outline: false`.

Estado (prueba de 140×108 con personaje propio, árbol, camino y suelo, comparada a ojo a la misma escala): misma familia de color, tamaño y lectura; **no hay paridad**. Falta: hojas con forma propia y más contraste dentro de la copa (hoy se leen como textura repetida), densidad (arbustos, flores, raíces, rocas y props que se superpongan), un personaje con volumen de pelo y pose, retratos de diálogo y UI con tipografía.

## Personajes: sin redondez, como Octopath Traveler (2026-12-18)

El usuario rechazó los personajes redonditos y pidió mirar Octopath Traveler (Square Enix, Steam 921570). Esto manda para personajes; Little Witch sigue mandando para el entorno y la paleta cálida.

Medido en capturas 1920×1080 reconstruyendo la rejilla (la de campo es aproximada, el juego la filtra y la inclina en 3D):

| Sprite | Píxel en pantalla | Tamaño nativo |
| --- | --- | --- |
| Aldeano en el mapa | ≈ 3,6 px | ≈ 14×26 |
| Héroe con armadura en el mapa | ≈ 3,6 px | ≈ 18×33 |
| Combate (pose en zancada) | ≈ 5,8 px | ≈ 40 filas |

Cómo se logra la silueta angulosa con `compose_sprite_parts` (`rows`):

- Unas 2,5 a 3 cabezas; hombros estrechos; aire entre brazos y cuerpo y entre las piernas.
- Pelo en mechones con puntas sueltas y un flequillo que cruza la frente; nunca un casco liso.
- Cejas sobre los ojos, mirada a un lado (3/4), barbilla en punta, boca de 2 px.
- Al menos una diagonal larga que rompa la caja: bufanda o capa al viento, faldón en punta, arma inclinada.
- Luz dura desde arriba a la izquierda, lado opuesto claramente oscuro.

**Corrección del usuario (2026-12-18):** la prueba de 44 px salió muy deformada y la quiso más pequeña, como Octopath. Medidas de cuerpo entero en poses de pie (combate): ≈ 32 px de alto, cabeza con pelo 11 a 13 px. Lo que se usa desde entonces:

Cuarta ronda (la tercera, con humanos de 35 px y 13 filas de piernas, también fue rechazada): las proporciones se miden en píxeles de la referencia antes de dibujar. Sprites de la familia Octopath (Champions of the Continent, en la wiki de Fandom, `CotC <nombre> Sprite.png`; el tamaño nativo es un tercio):

| Medida (cuerpo entero de 33 a 34 px) | Filas o píxeles |
| --- | --- |
| Cabeza con pelo o sombrero | 10 a 15 filas, unas 15 de ancho (2,5 a 3 cabezas) |
| Cuello | ninguno: la barbilla pisa los hombros |
| Torso y faldón | 13 a 17 filas, unas 19 de ancho con brazos |
| Brazos | doblados, gruesos, puños de 4×4 separados del cuerpo |
| Piernas y botas visibles | solo 5 a 7 filas, pies muy separados y puntas hacia fuera |

Proporción aprobada por el usuario sobre `Aseprite_MCP_arte/estilo_hd2d/aventurero_v5.aseprite`; el grupo de frente está en `party_v5.aseprite`. Un enano usa unas 28 filas con las mismas reglas y piernas de 4 a 5.

Vista de lado: no es un perfil plano sino un giro de 3/4 (se ven los dos ojos, el torso casi entero, el brazo cercano completo, el lejano medio tapado y los pies a distinta altura). Las tres vistas del grupo están en `party_v5_vistas.aseprite`.

Sombreado por material: cinco tonos (profundo, sombra, base, luz y brillo), no tres. La sombra gira a frío y la luz a cálido; la tela lleva vetas verticales estrechas de luz; hay sombra proyectada bajo el flequillo, el casco, la barbilla y los brazos; la luz entra por arriba a la izquierda en las tres vistas. Se escribe en la rejilla (`get_pixels` en modo mapa y `draw_pixel_map`), sin cambiar la silueta.

Cara (medida en las referencias): el interior es estrecho, unos 6 px entre los bordes de los ojos, con pelo, barba o capucha bajando por los dos lados. Cada ojo es de 2x2: fila de arriba oscura (párpado y ceja en sombra), fila de abajo blanco hacia fuera e iris de color hacia dentro, separados por 2 px de piel. Sin nariz dibujada, boca de 2 px en sombra de piel y barbilla en punta. De 3/4 son el mismo par de ojos desplazado hacia el lado al que mira. La piel es más cálida y oscura que un melocotón claro.

**Brecha medida y cerrada en parte (2026-12-18).** Siete sprites de la misma familia (33 a 44 px) frente a `party_v5`, con la misma medición:

| Medida | Referencia | `party_v5` | Reparto de Arhalies |
| --- | --- | --- | --- |
| Píxeles por figura | 362 a 494 | 516 a 639 | 497 a 569 (adultos) |
| Luminosidad mediana (Oklab) | 0,30 a 0,49 | 0,43 a 0,55 | 0,28 a 0,45 |
| Borde casi negro | 47 a 87 % | 87 a 100 % | 55 a 65 % |
| Píxeles sin vecino igual | 45 a 69 % | 13 a 25 % | 36 a 41 % |

Lo que cambió la lectura: contorno teñido en el lado de luz, muchos más tonos oscuros, torso de unos 10 px, pelo en mechones con puntas, un acento de color y una pose propia por personaje. Receta en `characters.md`. Sigue por debajo en densidad de detalle y en masa. `stats.finish` usa estas cifras; perseguir "píxeles sin vecino igual" con un damero sube el número y empeora el dibujo.

Armas: van dibujadas antes del puño, y el puño encima. Espada ≈ 15 px con guarda visible; bastón apenas más alto que la maga; hacha con hoja de 9×7 y mango hasta el suelo; arco ≈ 24 px agarrado por el centro, cuerda del lado del cuerpo y nunca cruzando la cara. De frente y de espalda el arma cambia de lado de la pantalla: es correcto.

Entorno con la misma idea: copas como ramilletes de hojas en punta (11×9) superpuestos de abajo arriba, sobre un plano claro arriba a la izquierda y otro oscuro abajo a la derecha (sin esos planos las luces se ven como lunares); rocas facetadas en 3 tonos; raíces en punta.

Estado: la prueba (`Aseprite_MCP_arte/estilo_hd2d/`) es más grande que un sprite de campo de Octopath, con contorno negro completo y colores más planos. **No hay paridad**; el desenfoque y la iluminación HD-2D son del motor del juego, no del sprite.

## Lo que comparten (el estilo a reproducir)

- Contorno oscuro y continuo, casi negro con tinte (púrpura o azul), que separa cada masa; en las refs 4–5 se vuelve selectivo y de color.
- Entre 2 y 3 tonos por material (base, sombra, luz) con desplazamiento de matiz, y un único punto de luz coherente.
- Paleta contenida y compartida por toda la escena: la ref 5 lo consigue con unos 48 colores.
- Formas con intención: flequillo en mechones, orejas, cuello, capas de ropa, herrajes, botas de dos tonos; detalle en clusters de 1–2 px, no ruido.
- Personajes chibi de cabeza grande (≈ 2 cabezas), legibles a 1x, con variaciones sistemáticas (pelo, color, equipo) sobre un cuerpo común.
- Entornos construidos con una biblioteca de tiles repetibles, con transiciones y variantes, no con ruido aleatorio.

## Brecha medida frente a lo que el MCP produce hoy

- **Dibujado a mano por el modelo** con `draw_pixel_map` (prueba de 32×48, mitad espejada): sale limpio y legible pero rígido, simétrico y de caja; estimado en torno al 40 % del nivel de la ref 1. Se acerca solo con varias pasadas y asimetría deliberada.
- **Escenas (refs 4–5):** no existe aún biblioteca de tiles, autotile de 47 variantes, ni composición con props y UI. La ref 5 es una ilustración enorme con una paleta de 48 colores y tramado: no es alcanzable con un generador aleatorio; exige tiles y props dibujados con intención y una escena montada con ellos.

## Qué hay que construir (en orden de retorno)

Restricción del usuario: el arte lo produce Claude a través del MCP; no se usan los recursos del PC ni generadores externos.

1. **Hecho (2026-12-17): vector a pixel art** (`svg_to_pixel_art`, `image_to_pixel_art`, `compare_with_reference`; ver `vector-pixel-art.md`). Claude dibuja en SVG con detalle y el MCP lo reduce a una rejilla real por capas. Medido: ogro de 72 px con estructura comparable a la ref 2 pero sin igualarla (falta variación de matiz); chibi de 75 px, cara legible, ≈ 60 % de la ref 1.
2. **Parcial (2026-12-17): acabado de personajes pequeños.** Añadido `shade`/`light` en las herramientas de vector (banda de sombra y de luz con cambio de matiz por región plana). Efecto medido: modesto; sube los colores (23 a 44 en el chibi de 48 px) y ensucia la cara, por eso va apagado por defecto. Un héroe de 14×20 px dibujado en SVG con paleta cerrada se lee dentro de una escena. Sigue faltando: manos con dedos, poses con peso y caras de ≤ 48 px, que exigen retoque píxel a píxel. Aplica a las refs 1 y 3 (≈ 31×50 px); el retoque se guía con `compare_with_reference`.
3. **Hecho en parte (2026-12-17): tiles, escenas y UI** (`autotile_blob47`, `compose_scene`, `make_ui_panel`; ver `scene-tiles-ui.md`). Medido contra la ref 4 a la misma escala: misma familia y ya coherente como escena de juego (suelo con manchas de varios tonos sin repetición visible, camino con borde y sombra, estanque con labio, setos irregulares, árboles con racimos de luz, y props y personaje dibujados a mano en rejilla: barril, cartel, tocón, setas, roca, babosa, héroe de 16×24). Sigue por debajo de la referencia en densidad, vegetación de borde, color y variedad; estimado (a ojo, no medido) en torno a tres cuartos de su nivel como escena tras pasar a campos planos con contornos de color, UI con texto e iconos y ogros a mano; por debajo en personajes y monstruos animados. Falta: UI ornamentada, retratos, más props y variantes, animaciones, y la ilustración de la ref 5 (432×712, ≈ 48 colores, con tramado).
4. **Hecho (2026-12-17): sprites por piezas** (`compose_sprite_parts`; ver `vector-pixel-art.md`). Los seis monstruos y el chibi en tres vistas, con diseño propio y al tamaño nativo medido, alcanzan un acabado muy cercano al de las refs 1–3 puestos a la misma escala (juicio a ojo del propio modelo, pendiente de revisión humana). Falta: menos textura interna que la referencia (roca, piel), poses frontales todavía simétricas, vistas 3/4 del chibi y animaciones. La causa principal del nivel anterior fue dibujar al doble de tamaño y sombrear por fórmula.
5. **Puerta de aceptación "contra la referencia"**: escala nativa, ≤ N colores, política de contorno, ruido y comparación lado a lado antes de dar nada por bueno. `TECHNICAL_PASS` nunca equivale a `ART_APPROVED`.

## Intento descartado (2026-12-17)

Se probó construir chibis a partir de **piezas dibujadas a mano y recoloreadas por código** y monstruos de 64×64 a partir de **volúmenes sombreados por fórmula** (elipsoides, tubos, polígonos) con detalles puestos a mano. Se comparó lado a lado con las refs 1, 2 y 3 a la misma escala y **no alcanzó el nivel**: figuras simétricas y rígidas, mismo cuerpo y cabeza en todas las variantes, monstruos lisos de perfil sin anatomía interna. Por el criterio fijado (si no iguala la referencia, no sirve) se descartó y se borró el código. Lección: añadir más piezas fijas o más fórmulas de sombreado no cierra la brecha; el nivel de las referencias exige otra fuente de detalle (dibujo con intención pose a pose, o imagen de origen convertida a pixel art de verdad).

## Criterio de aceptación honesto

Un asset cumple el objetivo solo si, puesto al lado de la referencia a la misma escala, un revisor humano no lo descarta por nivel. Las medidas (colores, escala, contorno) son condición necesaria y no suficiente. Hasta entonces el estado es `SEMANTIC_BASE_READY` o `TECHNICAL_PASS`, jamás `ART_APPROVED`.
