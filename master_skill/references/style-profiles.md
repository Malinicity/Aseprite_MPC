# Perfiles de estilo: SNES clásico, SNES premium y HD-2D

Un perfil convierte "quiero que se vea como un JRPG de 16 bits" en **presupuestos medibles** (lienzo, colores, rampas, contorno, frames, profundidad de paleta, quién ilumina). Se leen con `get_style_profile` y se contrastan con un sprite terminado con `validate_sprite_against_style`. Las dos herramientas cuentan y comparan; **no juzgan si el arte es bueno**: eso lo hace `render_preview(views=["color","value","silhouette"])` y la revisión visual (`ART_APPROVED` ≠ `TECHNICAL_PASS`).

## Qué respalda cada cifra

Cada afirmación de un perfil lleva una etiqueta, para no pasar por histórico lo que es hábito propio:

- `hardware`: límite de la máquina real. La paleta de un sprite SNES tiene 16 entradas (una transparente, 15 visibles); el color es de 15 bits (5 por canal).
- `reference`: cifra leída en juegos publicados por análisis públicos. Un personaje de Final Fantasy VI mide 16×24 px con ~12 colores en batalla; los de Chrono Trigger rondan 32–36 px de alto con ~12 colores.
- `convention`: presupuesto de este proyecto. Ajustable y **no** es una afirmación sobre ningún juego concreto.

## Los tres perfiles

| | `snes_classic` | `snes_premium` | `hd2d` |
| --- | --- | --- | --- |
| Uso | sprite de campo 16-bit | héroe o jefe de 16-bit tardío | sprite plano iluminado por el motor |
| Lienzo personaje | 16×24, 16×32, 24×32, 32×32, 32×48 | 32×48, 48×64, 64×64 | 48×64, 64×96, 96×96, 96×128 |
| Colores personaje | ≤16 (**error** si se pasa) | ≤32 | ≤48 |
| Rampas | 3–5 | 4–7 | 5–9 |
| Contorno | selectivo (casi negro o tono oscuro del vecino) | selectivo coloreado de 1 px | selectivo de 1 px; el motor aporta luz de borde y sombra de contacto |
| Walk / idle | 2–4 / 1–2 frames, 4 direcciones | 6–8 / 2–4, 4–8 direcciones | 8–12 / 4–8, 4–8 direcciones |
| Profundidad de paleta | 15 bits (BGR555) | 15 bits | RGB libre |
| Iluminación | pintada en el sprite | pintada en el sprite | del motor; entregar mapas `normal` y `emission` |

## Square Enix y Capcom: lo que se sabe y lo que no

- **Square Enix (sí documentado):** proporciones chibi con cabeza grande (en FFVI casi plana), una paleta de 16 colores por sprite, contorno selectivo según el personaje, y en los Pixel Remaster rediseño manual conservando la contención de detalle SNES. **HD-2D (Octopath Traveler):** personajes de pixel art planos "como papel" en un entorno 3D; luz, profundidad de campo y bloom los pone el motor, y se subió la densidad de tiles y color porque los sprites se veían escasos en pantalla grande.
- **Capcom (NO documentado aquí):** sólo consta la escala (23.039 frames dibujados a mano en *Street Fighter III: 3rd Strike*). No hay fuente pública fiable de su política de paleta o contorno ni de los límites de CPS-2/CPS-3, y este skill **no los inventa**. Para ese nivel de animación la vía honesta es dibujar a mano las poses clave con `draw_pixel_map` y comprobarlas con `export_onion_skin`, `export_motion_trail` y `validate_loop`.

## Cómo elegir y usar

1. `get_style_profile()` para listar; `get_style_profile("hd2d")` para leer uno entero (`basis` y `workflow` incluidos).
2. Declarar el perfil en el brief y en `style-bible.json` antes de dibujar. No mezclar perfiles en un mismo personaje.
3. Dibujar siguiendo el `workflow` del perfil.
4. `validate_sprite_against_style(archivo, perfil, subject)` tras cada pasada. Un `error` es un límite duro del perfil; un `warning` es una convención a revisar.
5. Mirar el resultado a 1x antes de declarar nada.

## Límites del generador PGF respecto a estos perfiles

PGF trabaja en 96×96 con proporciones de 3–5 cabezas (`Design.heads`), así que **sirve a `hd2d` y como base a `snes_premium`, no a `snes_classic`**: un chibi de 16×24 con cabeza enorme se dibuja a mano con `draw_pixel_map`. Ver `references/pgf-workflow.md`.
