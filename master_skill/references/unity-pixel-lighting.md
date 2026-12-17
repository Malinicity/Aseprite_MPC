# Pixel-perfect y iluminación cinematográfica | Unity 6.6 URP 2D

## Separar dos problemas

1. **Geometría/presentación:** pixels de sprites deben mantenerse íntegros y estables en movimiento. Resolver resolución virtual, PPU, cámara, pivotes, filtrado y render texture.
2. **Iluminación:** el renderer de Unity mezcla luz RGB en píxeles de viewport; `Filter=Point` NO convierte automáticamente todas las luces, sombras, bloom o normal maps en paletas discretas. Resolver con dirección artística (luz pintada o cuantizada y QA).

## Pixel Perfect Camera: detección obligatoria

- URP 2D: `UnityEngine.Rendering.Universal.PixelPerfectCamera`, integrado en URP. En **Built-in** usar `UnityEngine.U2D.PixelPerfectCamera` del paquete `com.unity.2d.pixel-perfect`; las dos APIs y sus opciones NO son equivalentes. Fuente primaria 2026: https://docs.unity.com/en-us/engine/6000.6/manual/unity2d/2d-urp/2d-pixelperfect . Fuente técnica versionada: https://github.com/Unity-Technologies/skills/tree/main/skills/2d-pixel-perfect .
- Definir `assetsPPU` = PPU de los sprites; `refResolutionX/Y` según style bible. 320×180 escala entero a 1080p (6×), 480×270 a 1080p (4×), 640×360 a 1080p (3×). El pixel grid es la métrica de arte, no el tamaño total de pantalla.
- Sprites: Filter Point, Mip Maps Off, Compression None (validar por plataforma), pivote al pixel anchor real, no resize no-entero, Camera Orthographic. Revisar AA, dynamic resolution y postprocessing del proyecto. No aplicar el mismo perfil de postprocesado al UI nítido de pixel font por defecto.
- En URP la referencia `GridSnapping` (None/PixelSnapping/UpscaleRenderTexture) y `CropFrame` (Windowbox/etc.) tiene restricciones que deben consultarse para la versión activa. `UpscaleRenderTexture` puede no combinar bien con postprocesado/UI en la misma cámara; si se necesitan ambos, medir escena con composición y cámaras separadas.
- Probar 16:9 y ultra-wide: en monitores fraccionales (por ej. 1366×768) evitar stretch no entero si se exige una cuadrícula histórica estricta, aceptar letterbox o ajustar contenido/viewport de forma consciente.

## Modo de iluminación elegido por dirección de arte

| Modo | Ventajas | Riesgos | Evidencia mínima |
|---|---|---|---|
| `painted_lighting` | Reproducible, color exacto, barato | Horarios fijos, volumen menos dinámico | Día/noche swatches, lectura 1x |
| `urp2d_dynamic` | Light2D + ShadowCaster2D, normales/máscaras, cambios de hora | Interpolación RGB suave, desvío de paleta, prepass de normales | screenshot/clip, framebuffer delta, FPS |
| `palette_quantized_custom` | Limita tonos/gradiente a ramp atlas, sombras alineadas a grid | Shader propio no incluido, complejidad, render pipeline y GPU | prueba shader con video de cámara/luz, perfilado |

**Jamás llamar al modo custom una función que provee Malloy, ni instalar el shader Godot de SalvaPixel como shader Unity.** Es una estrategia a implementar y testear por separado. El código de terceros no se redistribuye sin revisar licencia.

## URP 2D Rendering, normales y máscaras

1. Crear proyecto `Universal 2D` o verificar que Renderer Data es `2D Renderer`. `Sprite-Lit-Default` reacciona a Light2D, `Sprite-Unlit-Default` no recibe luz 2D. Comprobar sorting layers seleccionadas por cada luz. Fuente: https://docs.unity.com/en-us/engine/6000.6/manual/unity2d/2d-urp/2d-index/2d-light-properties-explained
2. **Normal maps**: son *secondary textures*. Texture Type `Normal Map`, sRGB Off, align exacto con UV/rect de la sprite, y asignar `_NormalMap` en Sprite Editor. La luz debe usar `Use Normal Map = Fast/Accurate`. **Unity 6.6 advierte que las normales añaden un depth pre-pass por layer batch y pueden elevar coste**. Fuente: https://docs.unity.com/en-us/engine/6000.6/manual/unity2d/2d-urp/2d-index/secondary-textures
3. **Mask maps**: `Texture Type Default`, sRGB Off; `_MaskTex` como secondary texture; el blend style debe usar mask si se quiere que tenga efecto. A diferencia de SpriteMask, no es una máscara de visibilidad, sino de respuesta a luz. Mismo UV/tamaño que el diffuse. No mezclar brillos y oclusiones si se exportan en diferentes coordenadas/trims.
4. `ShadowCaster2D`: geometría/forma de sombra configurada por asset o layer; arboles y techos pueden requerir casters distintos, no uno automático por cada sprite de hierba. Elegir sorting layers coherentes; validar oclusión de personaje. Ver https://docs.unity.com/en-us/engine/6000.6/manual/unity2d/2d-urp/2d-index/2d-shadows .
5. `URP 2D Volumetric Lights` para niebla/volumen: usar de forma localizada, no convertir cada roca en emisor. La luz atmosférica y el glow no deben volver ilegible el borde del héroe. No suponer que la estética de Eastward se clona con un preset de Bloom.
6. **Performance:** en `Window > 2D > Light Batching Debugger` revisar batches; reutilizar una o dos blend styles y conjuntos de sorting layers compatibles. Cuantos más blends/sorting layers con luces distintas, más render textures. Fuente: https://docs.unity.com/en-us/engine/6000.6/manual/unity2d/2d-urp/2d-index/2d-light-batching-debugger

## Calidad visual: SNES-HD vs cinematic_pixel

- SNES-HD: casi todo el volumen pintado en Aseprite; real-time lights solo como acento, manteniendo 2–5 steps por material y outlines con contraste estable. Cuidado con luces que convierten una rampa de 4 colores en cientos.
- Cinematic: mantener módulos suelo/pared/tejado/foreground con separación de normal/occlusion y clima. Los rayos, bruma y luces ambientales deben aumentar profundidad y storytelling, no tapar el hit-feedback ni eliminar pixel edges. Revisión con escena en movimiento.
- Para cualquier modo: test A/B `lights_off`, `lights_on`, `camera_pan`, `animated_player_under_canopy`, `night_dusk_dawn`, screenshots 1x, GPU profiler y bandera `NOT_VERIFIED` si no se ejecutó.
