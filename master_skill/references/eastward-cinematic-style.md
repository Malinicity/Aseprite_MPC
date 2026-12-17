# Dirección cinematográfica original inspirada en técnicas de Eastward | engine-neutral

## Qué demuestran las fuentes

Pixpil describe un pipeline de Aseprite/Photoshop para assets, animación original detallada, separación de componentes arquitectónicos y mapas de relieve pintados manualmente, reconstruidos en un entorno espacial iluminado. Su engine es propio basado en MOAI. Nada de eso significa que un filtro, el MCP Malloy o el motor Unity/Godot produzcan automáticamente esa calidad. Fuentes: https://www.gamedeveloper.com/art/eastward-s-creators-share-insights-on-making-pixel-art-adventures ; https://www.gamedeveloper.com/business/road-to-the-igf-pixpil-s-i-eastward-i- ; https://eastwardgame.com/media/ .

## Vocabulario visual original (no copiar Eastward)

Un bioma Arhalies puede expresar decadencia tecnoarcana, vegetación ritual, cristales de maná y ruinas místicas. **No** recrear edificios, personajes, señales, personajes o mapas de Eastward. Diseñar siluetas arquitectónicas originales y narrativas locales nuevas. Trabajar con foreground para profundidad, planos medios jugables y background atmosférico; mantener rutas limpias con contraste inferior al del avatar. Los acentos saturados deben tener función narrativa, no ruido.

## Núcleo artístico Aseprite, independiente del motor

1. Concept de escena con vista 3/4, caminos, bloqueos, focales, profundidad, día/noche, escala del avatar y presupuestos de luz; *color script* propio para bioma.
2. Separar `ground_base`, `ground_transition`, `wall`, `roof`, `tree_trunk`, `canopy_fore`, `prop_mid`, `prop_front`, `fx`, `emissive_mask`, `occlusion_mask` y, si están justificados, `normal_map`/`mask_map`. Cada asset tiene source editable, pivote/slices contrato y deriva contextual.
3. Dibujar grandes masas y pasillos jugables primero. Color ramps coherentes, sombras de contacto, highlights localizados. Roturas, musgo, afiches o metal erosionado deben comunicar historia, no textura procedimental en cada píxel.
4. Iluminar escenas con pintura de base + capas de ambiente o mapa secundario según el motor. Pintar o corregir manualmente normal/height maps para objetos que realmente ganen profundidad; generadores automáticos pueden confundir brillos con volumen.
5. Animar de forma selectiva vegetación, humo, partículas, agua y emision. No convertir todo el mapa en un GIF ruidoso.
6. Verificar día/crepúsculo/noche, transición de interior/exterior, parallax, camera pan, occlusion de copa y personaje bajo luz. Sujeto original legible 1x incluso con FX encendidos.

## Handoff técnico por motor (NO duplicar proceso de dibujo)

- **Godot 4:** `references/godot-export.md`: TileSetAtlasSource/TileMapLayer, `PointLight2D`, `LightOccluder2D`, `CanvasTexture`; posibilidad de shader paletizado original inspirado en idea general de `SalvaPixel/PixelLight` (licencia MIT, no redistribuido).
- **Unity 6.6:** `references/unity-6-export.md` y `references/unity-pixel-lighting.md`: `SpriteRenderer` / Tilemap, `SortingGroup`, URP 2D Renderer, `_NormalMap`/`_MaskTex`, `ShadowCaster2D`, PixelPerfectCamera URP, perfil de luces. Misma fuente visual y differente adapter.
- **Ambos:** `references/cross-engine-parity.md` y `references/portfolio-consistency.md`. El asset no se aprueba hasta que se vea junto a otros y a una cámara en movimiento en el motor objetivo.

## Repos y técnicas adicionales (material de consulta, no dependencies)

- Pedro Medeiros, `saint11/Saint11Tutorials` (CC BY 4.0): top-down, vegetación, sombras, tiles, caminar, FX. https://github.com/saint11/Saint11Tutorials
- `SalvaPixel/PixelLight` (MIT): cuantización de luz a swatches, snapping de luces, oclusión en pixel grid, DDA. **Es shader Godot, no se puede pegar en Unity**. https://github.com/SalvaPixel/PixelLight
- `azagaya/laigter` (GPL-3.0): normal/specular maps como herramienta externa opcional, sin incorporar fuente GPL al skill. https://github.com/azagaya/laigter
- Unity URP 2D y Pixel Perfect (documentación oficial) y Godot CanvasTextures: ver los runbooks específicos.

## Rechazos artísticos

| Problema | Acción |
|---|---|
| Glow y fog destruyen siluetas o aumentan paleta sin control | reducir densidad/opacity o cuantizar luces, revisar 1x |
| Texturas de fondo compiten con héroe | bajar valor/contraste de background y separar acentos |
| Sprites flotan, pie no conecta con suelo | corregir pivots y contact shadows antes de efectos |
| Parallax/occlusion en capas incorrectas | separar roof/wall/foreground y aplicar sorting por motor |
| Normal map deformada y brillos invertidos | alinear UV/rect, comprobar dirección de luz con plano simple |
| «Eastward filter» con assets genéricos | rechazar: la identidad se crea en autoría, no postproceso |
