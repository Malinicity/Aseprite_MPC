# Unity 6.6 | sprites, animación top-down, Tilemaps y biomas

## Animación por frames original

1. Tags de Aseprite independientes para `idle_n`, `idle_s`, `idle_e`, `idle_w`, `walk_n/s/e/w`, más acciones; si hay 8 direcciones mantener orden y convenciones fijas (no dar por hecho que Unity genera animator transitions).
2. En el importador Aseprite habilitar generación de Animation Clips y confirmar clip/timing por tag en Unity Editor. Declarar todas las duraciones en ms y el loop por acción. `Forward` está documentado en importador 5.x y se usa como contrato conservador; `Reverse/PingPong` y el comportamiento concreto de 6.0 se tratan como NO GARANTIZADOS sin inspección del paquete instalado.
3. Clips se conectan con Animator Controller o por código que utiliza el juego, dentro de una escena de prueba. Unity import no equivale a movimiento jugable, blending correcto o root motion.
4. Para rigging 2D a partir de capas, `com.unity.2d.animation` ofrece skeletal animation pero puede rotar/resamplear raster: exigir pixel snapping o decidir explícitamente un estilo más suave. No convertir animación frame-by-frame de alta calidad en bones por reflejo automático. Reservar técnica skeletal para sujetos/layers adecuados y testear deformaciones y AA.

## TileSets importados y RuleTiles

- Malloy `create_tileset_project` hace un scaffold Aseprite. Dibujar cada tile real; `create_tilemap_layer` y `paint_tile_pixels` operan en tiles de Aseprite. Repetición 3×3 y transiciones de terrenos 5×5 obligatorias.
- Unity importador Aseprite: **modo Tile Set** puede generar Tiles y Tile Palette para tilesets compatibles; las generaciones automáticas se ampliaron durante Unity 6.1. Ver versión exacta y tamaños de tiles; documentación previa señala que varios tile sizes en un asset pueden colapsar al primer tamaño.
- Rule Tile es componente de `com.unity.2d.tilemap.extras` (6.6: 9.0.1), pero **no nace automáticamente de los tiles de Aseprite**. Producir tabla de vecinos/corners y mapear a reglas explícitas. No prometer un «47-blob» funcional solo por tener 47 imágenes: revisar máscara de vecinos, prioridad de reglas y cobertura. `Rule Override Tile` es para variantes estructuradas.
- Una escena de bioma jugable requiere Grid/Tilemap, TilemapCollider2D/CompositeCollider2D si aplica, colliders de paredes, sorting por pivote/axis y entradas de NPC. Aseprite exporta arte, no física ni navegación.

## Dimensiones, escala, sorting y oclusión

- Si `tile_size_px=16` y `PPU=16`, un tile equivale a 1 Unity unit. Un personaje 64px alto ocupa 4 units, independientemente de su canvas transparente; validar proporción en escena, no solo su `Sprite.rect`.
- Mantener foot pivot en el mismo punto de referencia de todos los frames y direcciones. Unity `Sprite Editor` pivote puede requerir `Custom`; ver asset real importado antes de editar. No editar `.meta` manualmente.
- `Transparency Sort Axis`/sorting layers, `SortingGroup` y `Order in Layer`: diseñar `ground`, `wall`, `character`, `canopy_fore`, `vfx` con política de oclusión. En top-down 3/4 separar copa y tronco y comprobar que el personaje pueda caminar por detrás correctamente.
- Tileset seamless no significa sin repeticiones visibles: añadir variaciones, cambios de densidad por zona, bordes narrativos, degradados con rampas originales y colliders independientes.

## Guía de aceptación Unity (Editor obligatorio)

- Aseprite importado con clase de importer esperada, sprites y clips presentes, nombres y durations correctos, PPU coherente, no filtros suaves ni compresión dañina.
- Prueba de 4/8 direcciones y loop/one-shot: vídeo o timestamps y captura de Game View, no editor preview aislado. Caminata con pie plantado sobre grid y cámara pan.
- RuleTile sobre mapa aleatorio 10×10 + zonas 5×5 donde se comprueban todas las transiciones. `Grid`, Tilemap y Collider2D inspeccionados.
- Escena calibration con héroe + monstruo + bosque + interior/canopy + noche y luz, comparada con biblia visual. No declarar «bioma terminado» por exportar un atlas.

## Fuentes primarias

- `com.unity.2d.aseprite` versión 6.0.0: https://docs.unity.com/en-us/engine/6000.6/manual/packages-list/packages-all/pack-safe/com-unity-2d-aseprite
- Aseprite Features 5.0.2 (LÍMITES DOCUMENTADOS EN ESA VERSIÓN): https://docs.unity.cn/Packages/com.unity.2d.aseprite%405.0/manual/AsepriteFeatures.html
- 2D Animation 16.0.1: https://docs.unity.com/en-us/engine/6000.6/manual/packages-list/packages-all/pack-safe/com-unity-2d-animation
- Tilemap Extras 9.0.1: https://docs.unity.com/en-us/engine/6000.6/manual/packages-list/packages-all/pack-safe/com-unity-2d-tilemap-extras
- Unity Technologies skills, tile palettes: https://github.com/Unity-Technologies/skills/tree/main/skills/create-tile-palette-or-rule-tiles
