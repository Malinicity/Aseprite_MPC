# Auditoría senior: IA, flujos agénticos, Agent Skills, MCP | v3.0

**Corte:** 2026-11-11. Revisión hostil del skill como sistema que automatizaría autoría gráfica a escala de juego. Auditoría de fuentes pública Malloy y de skills Unity, inspección de scripts propios, pruebas locales sintéticas, mecanismos de permiso, límites de validación y fallos de integración. No se ejecutaron ejecutables Aseprite, Unity ni Godot ni se verificaron grafismos reales.

## Veredicto

**Listo como skill instalable y orquestador piloto. NO certificado como pipeline de producción E2E.** Contiene instructivos para editores reales, pero el importador Unity 6.0 y el ejemplo C# incluido no se compilaron/ejecutaron. El validador nunca falsifica `editor_runtime_tested=true`. No confundir cobertura de tests sintéticos con seguridad de dependencias ni calidad artística.

## Hallazgos severos, fijados y pendientes

| ID | Impacto | Prueba / vector | Resolución actual | Residuo |
|---|---|---|---|---|
| ENG-3-01 | BLOCKER | `preflight`/`look` de Pebbly y métodos de pixel-mcp no existen en Malloy | `SKILL.md` prohíbe traducción nominal; `malloy-integration.md` proporciona equivalencia conceptual, inspeccionar `tools/list` | Malloy puede actualizar herramientas; discovery dinámico obligatorio |
| ENG-3-02 | BLOCKER | Marca `release_ready` con sólo un engine comprobado | Manifiesto v2 `targets` + `engines`, validador `engine_ready[target]`, prueba `test_both_only_ready_with_both_engine_qa` | Flags y capturas aportadas aún son autoatestación |
| ENG-3-03 | HIGH | El JSON falsificado de un agente podría declarar imports correctos | Reporte de Unity debe tener schema, `asset_path`, hash origen, importer Aseprite, clips, sprites, versión/URP y output del Editor; `release_attestation_self_reported=true` | No hay firma del Editor. El script no autentica el JSON |
| ENG-3-04 | HIGH | Carpeta `Assets` o proyecto Unity incorrecto y dependencia ausente | `audit_unity_project.py`, lectura `ProjectVersion.txt` y packages-lock, require URP/tiles explícito | Un check estático no confirma renderer ni escena |
| ENG-3-05 | HIGH | Incompatibilidad de scripts/políticas 5.x vs importer v6 | `unity-6-export.md` y `unity-research-audit.md` separan evidencias 5.0.2 de hipótesis 6.0.0 | Validar `PackageCache`, Sprite Editor real |
| ENG-3-06 | HIGH | Godot `SpriteFrames.tres` no lleva slices/collision, y Unity no lo importa | `godot-export.md`, metadata externa y adaptador Unity `.aseprite`/PNG | Integración escenas y físicas depende de motor |
| ENG-3-07 | HIGH | Imagen original cambiada pero los dos engines conservan QA viejo | SHA-256 obligatorio en manifest v2 y cotejo con reporte Editor | Timestamps y capturas de gameplay aún no están ligados criptográficamente al manifest |
| ENG-3-08 | HIGH | Workspace escape, edición destructiva, bypass por `ALLOW_ABSOLUTE` | `safe_file` rechaza rutas fuera, diseño no-clobber y working copy, no ejecutar Lua arbitrario | Malloy PATH sandbox no protege binario, TOCTOU o malware en inputs |
| ENG-3-09 | MED | Test source `.aseprite` sintético parece edición verdadera | `tests/test_multi_engine.py` documenta header de 128 bytes y marca tests sintéticos | Debe haber health_check y roundtrip Aseprite real |
| ENG-3-10 | MED | Unity autoimport fallback PNG/JSON no tiene certificador equivalente al nativo | El validador NO acepta un probe de `.aseprite` como prueba de ruta PNG/JSON | Para habilitar release fallback hay que crear y probar editor importer/slicer alternativo |
| ENG-3-11 | MED | Etiqueta SNES-HD inventa hardware o coloreado automático | Estilos comunes + conversiones de motor separadas; `classic_snes_hw` distinto | Arte subjetivo queda fuera de pruebas automáticas |
| ENG-3-12 | MED | ZIP/instalador v2/v3 pueden extraviar archivos técnicos | `verify_skill.py` exige archivos, docs, JSON, inventario Malloy, no párrafos duplicados | Verificar con `Expand-Archive`, `install.ps1 -Replace` en PowerShell Windows |

## Revisión de arquitectura

**Correcto:** `SKILL.md` actúa como router, no como manual monolítico; referencias por demanda; capas `art-core`, `engine-godot`, `engine-unity`, `cross-engine-parity`; herramientas limitadas a validación estática local. La instrucción exige MCP registrado, versiones y firmas vivas; evita que un agente invoque `look` de Pebbly al servidor Malloy. `examples/unity/Editor/AsepriteMasterImportAudit.cs` es un **instrumento opcional** que el usuario debe autorizar e instalar en un proyecto, no un requisito oculto ni una dependencia binaria.

**No fingir automatismos:** ningún comando Malloy crea RuleTiles, ShadowCaster2D, AnimatorController, URP 2D Renderer, Godot terrains o collider shapes. `painted_lighting` es realizable con arte Aseprite; `palette_quantized_custom` es una estrategia de shader que requeriría implementación adicional y revisión de licencia, no incluida.

**Risk controls:** límites de tamaño de listas/pixeles en Malloy documentados, envío batch con `dry_run=True` sólo valida schema, edit tools guardan in-place, `overwrite=True` requiere control, no ejecutar `git` o scripts externos salvo necesidad y autorización. En el adaptador Unity distinguir `AssetImporter`/`UnityEditor` de runtime, `GraphicsSettings.currentRenderPipeline` y comprobar el 2D Renderer en UI: URP instalado no significa URP 2D activo.

## Reglas de aceptación futuras

Un QA de verdad requiere prueba física de `health_check` de Malloy, comparación `tools/list`, Aseprite roundtrip y reproducción del source, import de Godot y de Unity con el mismo SHA, inspector/logs, sample scene, tiempos de animaciones, pivotes, colisiones, mosaicos y condición noche/día. **Un JSON `status=PASS` puede ser manipulado**, por eso el reporte `release_ready=true` se denomina únicamente *READY_ATTESTED*, no certificado.

## Validez de pruebas actuales

En el paquete se incluye `python -m unittest discover -s tests -v` y `scripts/verify_skill.py`. **Al cierre del código v3:** 46 pruebas locales sintéticas aprobadas; verificadas las rutas, JSON, inventario de 165 nombres y ausencia de duplicados de párrafos largos. Se revisan fixtures de fuentes ficticias, hashes, import report, version branch y archivos faltantes. `examples/unity/...cs` requiere compilación en Editor de un proyecto de prueba para cerrar compatibilidad de API actual.
