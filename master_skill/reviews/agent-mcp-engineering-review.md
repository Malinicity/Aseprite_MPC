# Revisión como Ingeniero Senior de IA, MCP y Agent Skills | Aseprite_MasterSkill

**Corte:** 2026-11-11  
**Objeto:** interfaces MCP, agentes, contratos de entrada/salida, seguridad, instalación y validadores.  
**Método:** lectura cruzada de skill y fuentes verificadas por GitHub, revisión de código local, tests unitarios/estructurales y empaquetado. No se ejecutó servidor Malloy, instalación Windows ni editor Aseprite en este contenedor.

## Veredicto

**APROBADO para instalación como skill de Codex y pilotaje supervisado, sujeto a prueba E2E.** No presentar como integración de producción certificada. No incluye un MCP ejecutable, ni pretende serlo.

## Hallazgos, acciones y riesgo residual

| ID | Severidad | Condición | Resolución |
| --- | --- | --- | --- |
| EN-01 | BLOCKER | Comandos de Pebbly y Willibrandon no son invocables en Malloy | Tabla de intención→herramienta y prohibición de invocar nombres ajenos; `tools/list` manda |
| EN-02 | BLOCKER | `create_character_sprite` y otros scaffolds pueden emitir manifests completos sin dibujo real | Separación `SOURCE_STARTED`/`PIXELS_VERIFIED`/`ART_CRITIQUE`, pruebas de placeholders |
| EN-03 | HIGH | `ok:true` no significa `validation.passed` ni calidad visual | Veredicto anidado + QA artístico independiente y evidencia de preview |
| EN-04 | HIGH | Editing tools escriben in-place; `overwrite=False` sólo protege outputs nuevos | Working copy previa, espacio dedicado, cambios por batch acotados |
| EN-05 | HIGH | El path sandbox no asegura la integridad del binario ni del contenido del workspace | Prohibición `ALLOW_ABSOLUTE`; no ejecutar untrusted scripts; threat model explícito |
| EN-06 | HIGH | Export Godot `.tres` no incluye pivotes, hitboxes, TileSet, navegación ni import real | Handoff separado con slices JSON y verificación dentro de Godot |
| EN-07 | MED | API de Malloy puede evolucionar: 165 se basan en commit fijo | Inventario documentado y `audit_malloy_checkout.py` para drift; `health_check` obligatorio |
| EN-08 | MED | El instalador omitía `agents/openai.yaml` | **Corregido:** copia también la carpeta `agents` |
| EN-09 | MED | `-Replace` podía borrar una carpeta cualquiera con `SKILL.md` | **Corregido:** valida `name: aseprite-master-skill` antes de reemplazar |
| EN-10 | HIGH | El validador podía marcar `release_ready` sin `mcp_readback_ok` | **Corregido:** exige mcp readback, aprobación artística, prueba Godot, evidencia y cero blockers |
| EN-11 | MED | Los campos de QA son attestaciones del usuario/agente, no pruebas criptográficas | `release_attestation_self_reported=true`; documentación reconoce límites |
| EN-12 | RESIDUAL | Code review estático sin Aseprite 1.3/Godot 4 en Windows | **Pendiente real:** handshake, PNG round-trip, indexed palette, animación e import Godot |

## Principios de arquitectura aplicados

- **Skill como orquestador, no servidor MCP:** SKILL.md es entrada breve, referencias por disciplina, scripts limitados a QA local.
- **Sin alucinación de tools:** nombres verificados con código y `docs/TOOLS.md`; operaciones actuales del MCP prevalecen sobre documentación congelada.
- **Control de mutaciones:** working copies, no clobber para outputs, batch dry-run, comprobación de contadores, sin bucles automáticos de retry destructivo.
- **Resultados tipados en la práctica:** separación de éxito operativo, validación técnica, revisión estética y prueba de motor; se exponen estados parciales.
- **Evidencia:** hashes SHA-256 en outputs, manifests, comentarios y capturas, con commits fijos de fuentes auditadas.
- **Compatibilidad Windows:** installer PowerShell, usuario actual, sin modificar `config.toml` ni proyecto del juego.
- **Dependencias:** Pillow se usa sólo en scripts de validación, no se instala ni ejecuta automáticamente software de terceros.

## Pruebas locales

`python scripts/verify_skill.py`: valida frontmatter, rutas de referencias, JSON y 165 nombres únicos.  
`pytest -q`: **22 tests PASS** (no requiere Aseprite).  
`python -m compileall`: módulos Python compilables.  
Los tests simulan exportaciones PNG y un header mínimo de Aseprite, pero **no demuestran** que el editor abra un `.aseprite` real. Es un fixture deliberadamente limitado.

## Criterios obligatorios para autorizar producción masiva

1. Instalar el MCP Malloy en un workspace aislado; ejecutar `health_check` y verificar cuenta dinámica, ejecutable y round-trip real.
2. Prueba RGB y prueba indexed, incluyendo transparencia, paleta, lectura pixel map y variaciones de frame.
3. Ejecutar un `apply_operations(dry_run=True)` seguido de batch real, verificar rollback y render antes/después.
4. Crear personaje, ciclo, tilemap, slices y export Godot; ejecutar `validate_sprite_for_game_export` con criterios reales.
5. Godot carga `.tres`, reproduce tags, mantiene foot anchor, colisiones y orden por profundidad; observación con cámara móvil.
6. Verificación visual por crítico distinto o inspección humana; no aprobar por simple score 7/10.

## Límite honesto

El análisis de GitHub cubrió el árbol íntegro y los subsistemas relevantes; NO auditó línea por línea los 862 archivos de Pebbly ni ejecutó dependencias, editores o test suites upstream. Por tanto, «forense» significa **revisión estática con trazabilidad y amenazas identificadas**, no demostración de seguridad absoluta o comprobación runtime total. Un error reproducible en Windows tendrá prioridad sobre cualquier inferencia del informe.
