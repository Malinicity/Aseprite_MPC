# Perfil: SNES-HD original (16-bit disciplinado + acabado de alta definición)

## Lo que significa

`SNES-HD` aquí significa **art direction moderna que conserva gramática pixel art de JRPG 16-bit**, no promesa de compatibilidad SNES real. Los píxeles originales se dibujan en resolución baja o media y se presentan con nearest-neighbor, composición y VFX modernos. No convertir pixel art en pintura suavizada; aumentar canvas sólo cuando el detalle aporte lectura.

## Distinguir históricamente

- Hardware SNES real usa color **15-bit RGB (32,768 colores direccionables)**, modos BG con distintas profundidades de bit y sprites OBJ con paletas; 4bpp permite 16 entradas por paleta de OBJ, una transparente. Resoluciones típicas 256×224 / 256×239, con modos high-res especiales. NO existe una sola regla universal de “256 colores por todo el juego”.
- Este skill propone **presupuestos artísticos**, no límites de hardware: personajes 16–32 colores funcionales, enemigos 16–48, props 8–24, biomas con 48–96 colores compartidos. Pueden aumentar cuando la escena lo justifique.
- El tamaño 16×16 o 32×32 de tile es unidad de producción moderna. En SNES las bases gráficas se organizan en celdas 8×8; no confundirlas.

## Construcción

1. Escribir 4–7 rampas por material (piel, tela, pelo, metal, naturaleza, magia), ~3–5 pasos por rampa. Intercambiar tonos entre materiales si cumple diferencia de lectura.
2. Diseñar silueta primero, proporción de cabeza/cuerpo y accesorios identificables desde atrás/lado. Evitar 1px de detalle facial invisible a escala 1x.
3. Sombras por planos, no ambient occlusion difusa. Uso prudente de outlines coloreados, 1–2px según métrica física del píxel del proyecto.
4. Terreno: separaciones de pasto/tierra/roca/agua con clusters y transiciones intencionales; 3–5 variantes base para reducir repetición evidente, no lanzar ruido al azar.
5. Animación con 4 poses clave como punto de partida; 6–8 frames para dirección profunda, sólo si cada pose añade información. Trabajar con tags `idle_s`, `walk_s`, etc.
6. Combat VFX: preparación (anticipation) → contacto (más contraste) → recuperación; ataques legibles sin dependencia exclusiva de brillo.
7. Presentación: target viewport de diseño declarado (por ejemplo 320×180 o 426×240), integer scaling cuando sea posible y prueba de UI. Godot `texture_filter=Nearest` y movimiento/pixel snapping coherentes.

## Antipatrones

- Presentar una imagen reescalada con resampling bilinear y llamarla 16-bit.
- “Más colores = más HD”; “más frames = mejor movimiento”.
- Gradientes automáticos de 200 tonos, banding alrededor de todos los contornos, dithering de tablero sobre cada material.
- Duplicar un frame 8 veces y declararlo walking animation.
- Copiar una paleta de Chrono Trigger/Secret of Mana a partir de una captura; generar paleta propia acorde a dirección artística.

## Checklist de aprobación

Silueta legible y pies estables, max_palette respetado o waiver justificado; outline homogéneo; rampas jerárquicas, cada frame aporta pose; tile seam/repetición revisada; captura dentro de escena; archivo editable.

## Referencias investigadas

- `omer-metin/skills-for-antigravity/skills/pixel-art/references/patterns.md`: restricciones retro, selout, hue shifting, subpixel.
- `saint11/Saint11Tutorials` y `saint11.art/blog/pixel-art-tutorials/`: planificación, animales, top-down, volumen, vegetación y tiles.
- `alekmaul.github.io/pvsneslib/tutorials/` y `github.com/k0b3n4irb/opensnes/blob/main/docs/tutorials/sprites.md`: hardware y sprites; valores de hardware son restricciones *opcionales*, no condiciones por defecto.
