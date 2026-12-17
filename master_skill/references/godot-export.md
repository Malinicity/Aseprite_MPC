# Godot 4: contrato de exportación + limitaciones reales

## Salidas Malloy

`export_godot_spriteframes(filename, output, sheet_output=None, scale=1, texture_res_path=None, default_loop=True, overwrite=False)` emite **tres** archivos: `.tres` de `SpriteFrames`, `.png` packed atlas y `.json` con rects/tag metadata, una animación por tag (o `default` si no hay tags), tiempos de frames de Aseprite. Usa `default_loop` para **todas** animaciones; un one-shot attack/death debe reconfigurarse en Godot o exportarse por separado si difiere.

`export_slice_metadata(filename)` crea JSON con `type`, `id`, `bounds`, `pivot`, `nine_slice`, y datos de usuario para slices. **La existencia del JSON no crea nodos CollisionShape2D** ni lo conecta al `AnimatedSprite2D`.

No prometer que un `.tres` permite 8 direcciones automáticamente, ni colisión, ni navegación, ni TerrainSet. Godot necesita scripts/recursos de escena; si no se verificó, estado `GODOT_NOT_VERIFIED`.

## Checklist `.tres` y textura

1. Todos los paths referencian un archivo realmente importado en `res://` (no ruta de Windows).
2. `AtlasTexture` regiones dentro de bounds reales de la sheet; JSON y PNG comparten dimensiones, duración positive y fps.
3. `SpriteFrames` tags esperados presentes y spelling consistente con AnimationTree/código.
4. Idle/walk loop sí; ataque/hurt/death por lo general no, modificar caso por caso.
5. Pivote/foot anchor consistente entre frames; packed/trim puede perder offset visual si no se gestiona en engine. Probar sprite en AnimatedSprite2D con línea de suelo.
6. Filtrado `Nearest` y mipmaps/control de escala: escoger para caso real. Texture bleed puede requerir padding/extrusion; un atlas packed sin separación puede sangrar con filtros equivocados.
7. En escenas de iluminación moderna, verificar `CanvasTexture` normal map y especular como recurso externo.

## Tiles y mapas

El MCP permite tiles de Aseprite y export PNG, pero **Godot TileSetAtlasSource/TerrainSet/TileMapLayer son responsabilidad del pipeline de Godot**. Antes de afirmar que existe un bioma jugable: crear o importar atlas, asociar tiles ID y alternativas, bordes/terrain peering, colisiones por bases de árboles y paredes, navegación, sorting, y sample map. Generar definiciones de mapping cuando el usuario pida integración, no inferir que Malloy lo hizo.

## Pixel-cinematic lighting en Godot

Dos vías válidas que NO deben mezclarse por defecto:

**A. Native Godot 2D:** `CanvasModulate` para base, `PointLight2D`/`DirectionalLight2D`, `LightOccluder2D`, normal/specular en `CanvasTexture`. Godot advierte que lighting ocurre a resolución de viewport, NO al texel de cada sprite. `Nearest` solo no pixeliza luces/sombras; hay que cuantizar coordenadas para estética bloqueada. Controlar rendimiento y paletas.

**B. Palette-locked shader custom:** separar una paleta de iluminaciones por material, samplear nearest, dither de ramp step, snapping de luces, sombras en grid (DDA o método probado). Referencia técnica: `SalvaPixel/PixelLight`; no copiar shader sin evaluar licencia, GPU y exactitud, ni afirmar que está integrado. Este método reproduce una IDEA de iluminación pixel-perfect, no la tecnología privada de Pixpil.

## Verificación dentro de Godot

Prueba mínima: importar texture+`.tres` en escena separada, `AnimatedSprite2D` con 4/8 direcciones y one-shot, log de frames/timings, screenshot 1x/2x, árbol junto a avatar en `TileMapLayer`, occlusion de canopy, light change day/night; comprobar sin jitter o halos y medir FPS de escena. Si no hay Godot disponible, reportar `NOT_TESTED` explícito.
