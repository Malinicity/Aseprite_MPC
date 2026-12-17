# Paridad Godot 4 ↔ Unity 6 | especificación original por asset

## Principio

**Mis mismos píxeles no garantizan mi mismo aspecto.** Unity y Godot tienen importadores, sampling, lights, sorting y timelines diferentes. La paridad se prueba en dos proyectos con el mismo source y brief, nunca se afirma por tener exportaciones válidas.

## Campos source-of-truth

- `asset_id`, `source_sha256`, canvas, footprint en tiles, display-pixel metric, paleta autorizada, alpha policy, source layers, keys/poses, tags y duraciones por frame (ms), foot pivot en píxeles absolutos, colliders/interaction bounds como contrato semántico, normal/mask/occlusion aliases, plan de material.
- Godot: `.tres` + spritesheet/JSON, `default_loop` debe corregirse por tipo de tag; foot pivot, collisions, terrains en engine.
- Unity: `.aseprite` nativo importado, AnimationClip tags/loop, Sprite Editor pivots/Collider2D, RuleTile; normal maps secundarias.
- `source_sha256` de Aseprite exportado al manifest y comprobado antes de integrar; cambios nuevos invalidan evidencias previas de engine.

## Matriz de pruebas de paridad por asset

| Prueba | Godot | Unity | Rechazo |
|---|---|---|---|
| Silueta | Screenshot 1x en AnimatedSprite2D | Screenshot 1x en SpriteRenderer | forma diverge |
| Pivot | ancla sobre grid y CollisionShape2D | Sprite.pivot/PPU/Collider2D | deriva de pie/posicion |
| Animación | cada tag, `SpriteFrames`/loop | AnimationClip por tag, Animator/loop | nombres o duración semántica distinta |
| Tile | TileSetAtlasSource, terrains | Tile Palette, RuleTile | seams/corners o collider distinto |
| Luz | CanvasTexture+Light2D/pintada | URP 2D SecondaryText+Light2D/pintada | se pierde lectura o colores críticos |
| Rendimiento | frametime plataforma | frametime plataforma | presupuesto excedido |

## Política de cambios

Cambiar paleta, canvas, trim, tags, pivots o mapas normales invalida pruebas E2E de ambos motores, aunque el cambio haya nacido por un error en uno. Volver a exportar y repetir pruebas pertinentes. Si un motor importa y otro no: reporte por separado y deuda explícita, NO degradar la fuente para satisfacerlo sin revisar la dirección de arte.
