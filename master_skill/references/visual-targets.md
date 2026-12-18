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

## Lo que comparten (el estilo a reproducir)

- Contorno oscuro y continuo, casi negro con tinte (púrpura o azul), que separa cada masa; en las refs 4–5 se vuelve selectivo y de color.
- Entre 2 y 3 tonos por material (base, sombra, luz) con desplazamiento de matiz, y un único punto de luz coherente.
- Paleta contenida y compartida por toda la escena: la ref 5 lo consigue con unos 48 colores.
- Formas con intención: flequillo en mechones, orejas, cuello, capas de ropa, herrajes, botas de dos tonos; detalle en clusters de 1–2 px, no ruido.
- Personajes chibi de cabeza grande (≈ 2 cabezas), legibles a 1x, con variaciones sistemáticas (pelo, color, equipo) sobre un cuerpo común.
- Entornos construidos con una biblioteca de tiles repetibles, con transiciones y variantes, no con ruido aleatorio.

## Brecha medida frente a lo que el MCP produce hoy

- **PGF (96×96, 3–5 cabezas, realista)** no sirve para este estilo: ni el lienzo, ni la proporción chibi, ni el contorno selectivo. Su salida tiene ≈ 100 píxeles aislados y 2 rampas detectadas donde la referencia usa clusters limpios.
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
