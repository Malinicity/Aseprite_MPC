# Segunda revisión independiente v4: dirección de arte + ingeniería de agentes

## 1. Revisión desde dirección de arte AAA

**Aprobación documental condicionada**. El núcleo no confunde la calidad de arte con la existencia de un PNG, una hoja de sprites o un reporte numérico. La v4 conserva los contratos artísticos de la v3 y los concentra en el flujo P0–P8 sin duplicarlo para cada cliente. Exigencias antes de salida:

1. **Bible de estilo y escena de calibración.** Un héroe, criatura, árbol, suelo repetible, interfaz y escena de combate deben compartir escala de píxel, paletas y lenguaje material. Un sprite puede ser excelente solo y fallar en juego.
2. **Lectura a resolución real.** Silueta, valores, figura/fondo, complejidad de clusters, edge hierarchy y ausencia de halo. El modelo debe ver `render_preview` real; si no, una persona o un host visual lo tiene que revisar.
3. **Estética SNES-HD vs cinematográfico.** El perfil SNES-HD usa clusters y restricciones seleccionadas voluntariamente, sin atribuir capacidades ficticias a hardware; el cinemático separa arte base de iluminación/oclusiones en Godot/Unity. No mezclar un shader Godot con URP como si fueran intercambiables.
4. **Animación auténtica.** Contacto/down/pass/up, anclaje de pie, profundidad de partes, timming y loops inspeccionados. Duplicar frame con offset o scaffold de 8 direcciones NO equivale a animación de calidad profesional.
5. **Tiles y biomas.** Pruebas de repetición 3x3/5x5, variación controlada, bordes y transición, coherencia de ritmo visual y densidad narrativa. No entregar un tileset por el simple hecho de que Aseprite lo exporta.
6. **Crítica fría.** Decisiones justificadas contra el brief, hallazgos con coordenadas, comparativas A/B, máximo 3 iteraciones; no forzar cambios si degradan el resultado.
7. **Originalidad y canon.** Eastward es referencia de técnicas, no fuente para reutilización de arte protegido. No copiar diseños, fondos ni sprites.

**Hallazgo nuevo:** al habilitar modelos locales y Claude Desktop, la ausencia de canal de imagen puede producir «aprobaciones ciegas». Resuelto normativamente por `VISUAL_QA_BLOCKED`; QA real sólo con modelo multimodal capaz y evidencia de que ve el PNG. **No queda certificado un asset de calidad AAA hasta un piloto artístico real.**

## 2. Revisión desde ingeniería sénior IA / MCP / Agent Skills

- **Arquitectura:** un núcleo de instrucciones y referencias, adaptadores por cliente sólo para instalación/configuración; exportadores Godot/Unity permanecen separados. Evita versiones divergentes de 5 archivos `SKILL.md`.
- **Contrato Agent Skills:** nombre lowercase kebab-case, descripción menor a 200 caracteres, `SKILL.md` en raíz de carpeta, progressive disclosure y rutas relative. Claude upload ZIP usa la estructura correcta, no `.mcpb` inventado.
- **Contratos MCP reales:** `tools/list` y schemas reales preceden a cualquier workflow. Malloy expone 165 herramientas documentadas pero es el runtime quien confirma versión. No se invocan comandos de Pebbly ni Pixel Plugin.
- **Seguridad:** instalación sin modificar configuraciones existentes, fragmentos de config no destructivos; workspace dedicado; controles de rutas/traversal, staged SHA, rollback. Nunca auto-instalar ejecutables externos.
- **Portabilidad:** rutas propias para Codex, Claude Code, Antigravity, OpenCode y Hermes; Claude Desktop mediante ZIP, y fallback para clientes genéricos sin Agent Skills. Distinción Windows/WSL explícita.
- **Observabilidad:** separar error del editor, falta de herramientas y bloqueo visual; QA/engine sólo con evidencia de editor, no con JSON self-report.
- **Pruebas:** pruebas de regresión v3, tests nuevos de formato TOML/JSON/YAML, generaciones no destructivas, ruta de 5 hosts, flags booleanos, instalación y rollback con fallas simuladas. `install.ps1` es wrapper del instalador Python para permitir pruebas fuera de Windows.

**Críticos no resueltos experimentalmente:** no existe test de aceptación en Aseprite del usuario ni arranque de hosts para comprobar creación de sprites, calidad estética o integraciones completas con los dos motores. La v4 está **preparada para pruebas de campo**, no certificada visualmente. Esta distinción es parte obligatoria del release gate.
