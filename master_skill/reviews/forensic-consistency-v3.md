# Auditoría cruzada de congruencia y redundancia | v3.0

**Objetivo:** verificar que la incorporación Unity no reduzca el soporte Godot, no duplique la dirección artística, no invente herramientas Malloy, no eleve inspecciones estáticas a certificaciones y no herede incompatibilidades de skills ajenos.

## Método reproducible

1. Definir fuente de arte compartida `.aseprite`, medir su SHA-256 y marcar su versión de arte. Separar contratos `targets:godot4/unity6` en manifest v2; preservar manifest v1 para proyectos antiguos.
2. Revisar inventario Malloy contra lista fijada de 165 herramientas y sus operaciones significativas (GitHub commit `ebf1f2bc16d8a59211e03a7ed44b545699697270`); `tools/list` del MCP vivo prevalece si cambia.
3. Leer docs Unity oficiales y `Unity-Technologies/skills` commit `60f95e6d4beaeacf4dfdff7829ec9b35008a0be0`; aislar configuraciones específicas bajo `references/unity-*`.
4. Verificar `SKILL.md` como orquestador P0–P8 sin instrucciones contradictorias de Godot/Unity; refs se consultan selectivamente.
5. Analizar paths Markdown, estructura Agent Skills, JSON templates, scripts Python, requisito de evidencia, observaciones y gates multi-engine mediante `scripts/verify_skill.py` y `unittest`.
6. Criterios de arte sometidos a revisión fría formal, registrados en `art-direction-review-v3.md`.

## Mapa de autoridad documental (una sola fuente por tema)

| Tema | Documento que manda | Los demás sólo referencian |
|---|---|---|
| Orquestación de fases y gate general | `SKILL.md` | `README.md` (uso), `agent-architecture.md` (patrones) |
| Selección de motor y estados | `references/engine-routing.md` | `cross-engine-parity.md` (comprobación) |
| Estética/autoría y dos perfiles | `references/art-direction.md`, `snes-hd-style.md`, `eastward-cinematic-style.md` | Destinos técnicos sin repetir receta artística |
| Herramientas y hardening Malloy | `references/malloy-integration.md` | `forensic-audit.md` (evidencia histórica) |
| Godot native | `references/godot-export.md` | `engine-routing.md` (resumen) |
| Unity import/PPU/Editor | `references/unity-6-export.md` | `unity-research-audit.md` (fuentes) |
| Unity lights/pixel perfect | `references/unity-pixel-lighting.md` | `eastward-cinematic-style.md` (glosario visual) |
| Unity Tilemap/Animation | `references/unity-tilemap-animation.md` | `tiles-biomes.md` (authoring) |
| Validación técnica automatizada | `scripts/validate_assets.py` + manifest schema v2 | `quality-gates.md` (interpretación/atestado) |

## Hallazgos de consistencia

| ID | Riesgo | Acción |
|---|---|---|
| C-01 | El README dice «Unity importa slices automáticamente» sin soporte público en 6.0 | Cambiado: 5.x declara slices no soportadas, 6.0 debe inspeccionarse |
| C-02 | «Forward-only» de la documentación 5.x se atribuye a la 6.0.0 | Convertido en contrato conservador con caveat y test de Editor |
| C-03 | Godot y Unity eran un único boolean `godot_imported` | Manifest v2 usa `engines` independientes, v1 sigue compatible |
| C-04 | Validación de fuente sin identidad común | `source_sha256` requerido en v2 y en reporte del importador Unity |
| C-05 | JSON de un solo destino certifica ambos | `release_ready` condicionado a todos los `targets`; negativo si falla cualquiera |
| C-06 | PNG/JSON alternativo en Unity se aprobara con probe del importador nativo | Bloqueado, exige pipeline/probe específico que aún no se incluye |
| C-07 | Art review afirma tener evidencia pero ésta no existe | Validación de paths/archivos reales; no afirma verificar belleza |
| C-08 | Repetición de principios de sombreado SNES en documentos de motor | Estilo en ref artística única; referencias técnicas sólo limitaciones de renderer |
| C-09 | Paquetes de Unity cambian con la rama del Editor | Preflight de versiones y lockfile; no hardcode en proyecto LTS |
| C-10 | Instalador global pisa otro directorio existente | `install.ps1` exige nombre de skill válido y `-Replace` explícito |
| C-11 | Un estado `READY_ATTESTED` aparenta garantizar runtime | `release_attestation_self_reported=true`, salvo verificación manual de evidencia |

## Cobertura de fuentes y licencias

- Fuentes previas Malloy, Pebbly, Omer, Willibrandon: `references/forensic-audit.md`; código e instrucciones revisadas con commits, sin incrustar su software en paquete.
- Unity 6.6 y skills oficiales: `references/unity-research-audit.md`; versiones y límites de importer 6.0 vs documentación 5.x explícitos.
- Art core SNES-HD, Eastward, Medeiros, PixelLight: `references/source-provenance.md`; cita de técnicas, arte original y no inclusión de imágenes/sonidos/código con licencias restrictivas.

## Informe final de límites

**PASADO en análisis estático:** estructura del skill, contratos, rutas referenciadas, prevención de falsos positivos conocidos y **46 tests sintéticos locales**. **PENDIENTE antes de declararlo pipeline de producción certificado:** compilación C# dentro de Unity 6.6/6.3, configuración real de importador `com.unity.2d.aseprite` 6.0, prueba real Aseprite/Malloy y prueba Godot/Unity de sample scene y captura artística. Se enumeran como pendientes de verificación, no como fallos que se ocultan.
