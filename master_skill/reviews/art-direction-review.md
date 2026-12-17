# Revisión como Director de Arte Senior | Aseprite_MasterSkill

**Corte:** 2026-11-11  
**Objeto:** instrucciones del skill, dos perfiles de estilo, pipeline de personajes/animación/tiles/biomas, gates artísticos.  
**Método:** revisión de escritorio de coherencia artística, criterios de aceptación, ergonomía para un agente generativo y riesgo de degradación visual. No hubo nuevos sprites generados ni una prueba artística ciega con Aseprite.

## Veredicto

**APROBACIÓN CONDICIONAL como guía de dirección de arte. NO aprobado como sistema que garantice pixel art AAA.** Faltan pruebas visuales con sprites originales y consistencia de un lote de assets. Un skill enseña al agente qué hacer y cómo juzgar, no crea una facultad perceptiva ni artística que el modelo no tenga.

## Hallazgos y resolución

| ID | Gravedad | Evaluación crítica | Resolución aplicada |
| --- | --- | --- | --- |
| AD-01 | BLOCKER inicial | Aprobar assets aislados permite un hero fino, árbol gordo y escenario con píxel disparejo | **Cerrado en diseño:** `portfolio-consistency.md` + `style-bible.json` + calibration pack e inspección cruzada |
| AD-02 | HIGH | Sin diferencia entre SNES hardware y SNES-HD se inducen restricciones falsas | **Cerrado:** `snes-hd-style.md` distingue presupuesto artístico de BPP y modo OBJ/BG |
| AD-03 | HIGH | Imitar Eastward como paleta o filtro no reproduce lectura/composición/atmósfera | **Cerrado en diseño:** pipeline modular con máscaras, luz y profundidad. Está prohibido copiar assets protegidos |
| AD-04 | HIGH | 8 frames copiados del mismo sprite producen un walk técnicamente válido y artísticamente inútil | **Cerrado en criterios:** key poses obligatorias, filmstrip/loop, foot anchor, diversidad real |
| AD-05 | HIGH | Un render con textura vistosa puede perder legibilidad 1x en juego | **Cerrado en criterios:** `actual/value/silhouette` + personaje sobre terreno + jerarquía de contraste |
| AD-06 | MED | Un generador IA tiende a inventar microdetalle/ruido en biomas | **Cerrado en reglas:** variantes controladas, no noise uniforme, matrices 3x3/5x5, focos narrativos |
| AD-07 | MED | Sombras e iluminación de shader pueden romper paleta y crear crawling | **Cerrado en diseño:** PixelLight como referencia y pruebas obligatorias de color/jitter en Godot |
| AD-08 | MED | Correcciones de una IA pueden empeorar un buen sprite por retoque interminable | **Cerrado en proceso:** 3 iteraciones máximo, snapshot, comparación A/B, MAJOR/BLOCKER priorizados |
| AD-09 | RESIDUAL | Calidad del arte final depende de visión/modelo, referencias y capacidad de edición pixel-by-pixel | **Abierto hasta prueba real:** producir calibration pack, contrastarlo con bible y fallar explícitamente si no alcanza |

## Evaluación estética por perfil

### SNES-HD

El documento impone clusters legibles, rampas conscientes y sombras por planos. Evita confundir tecnología vieja con un catálogo de restricciones universales y evita que «alta definición» se convierta en bilinear de sprites antiguos. El riesgo principal es sobrecargar personajes de 128×128 que quedan ilegibles a tamaño nativo; la comprobación `actual` y contexto son obligatorias.

### Pixel art cinematográfico

El documento define capas de foreground/midground/background, geometría de techos/paredes separada, material, emisivos, máscaras, luz y oclusión en Godot. Admite que Malloy por sí solo no construye un mundo 3D/2.5D. La referencia a Eastward es de proceso y características generales, no licencia para copiar grafismos, personajes o escenografía.

## Aceptación del primer lote real

Exigir antes de decir «art pipeline validado»:
1. Un personaje original top-down 3/4 en 4 direcciones con `idle` y `walk`, poses distinguibles, contorno consistente y pie anclado.
2. Un monstruo de anatomía distinta, preferiblemente cuadrúpedo, que no parezca simple recolor.
3. Material seamless 3×3, transición 5×5 y un árbol grande a escala del personaje.
4. Captura de escena 1x + 2x y en dos condiciones de luz, con avatar, UI y props.
5. Revisión ciega independiente que reporte problemas localizables y aprobación o rework; en A/B conservar el mejor resultado, no el último.

## Regla final del Director

**Si el objeto sólo es bonito a zoom 800%, no está terminado. Si cada recurso tiene una dirección de arte diferente, el juego tampoco.** Ningún contador, estrella GitHub ni volumen de herramientas puede suplantar esa verificación.
