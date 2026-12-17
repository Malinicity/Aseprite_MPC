# Aseprite_MasterSkill v4.0 | Godot + Unity + agentes locales

**Skill agéntico portable:** producción original de sprites, animaciones, criaturas, terrenos y biomas pixel-art SNES-HD o cinematográfico, con Aseprite y [`MalloyTheDev/aseprite-mcp`](https://github.com/MalloyTheDev/aseprite-mcp). Mantiene los adaptadores Godot 4 / Unity 6 y los criterios de arte de la v3, con acceso desde **Codex Desktop/CLI, Claude Desktop, Claude Code, Google Antigravity, OpenCode y Hermes Agent**. La compatibilidad con otros hosts es condicional a que implementen Agent Skills/MCP y acceso real a imágenes.

## Qué instala y qué no

El ZIP contiene un `SKILL.md`, referencias, scripts y pruebas; **no instala Aseprite, Malloy, Unity, Godot, paquetes de terceros ni configura MCP**. Un skill instruye; el servidor MCP ejecuta; un modelo con visión valida el arte. Claude Desktop requiere un ZIP importado en la UI y una configuración MCP independiente. No se creó un archivo `.mcpb` (Desktop Extension), y no se finge uno.

## Instalación en Windows (PowerShell)

Extraé este ZIP, abrí PowerShell en la carpeta `aseprite-master-skill` y revisá los destinos antes de instalar:

```powershell
.\install.ps1 -Client All -DryRun
```

Para instalar todas las copias nativas de una vez:

```powershell
.\install.ps1 -Client All
```

Si tenés la v3 instalada y autorizás su reemplazo:

```powershell
.\install.ps1 -Client All -Replace
```

Para clientes específicos:

```powershell
.\install.ps1 -Client Codex,Antigravity,OpenCode,Hermes -Replace
```

Para instalarlo solamente en un proyecto, donde los clientes compatibles descubren `.agents/skills`:

```powershell
.\install.ps1 -Client Codex,Antigravity,OpenCode,Hermes -Scope Project -ProjectRoot 'C:\Proyectos\MiJuego'
```

**Hermes en WSL:** se debe ejecutar el instalador Python **desde el mismo entorno WSL donde corre Hermes**; no confundás `$HOME` de Windows con el de Linux:

```bash
python3 scripts/install_skill.py --clients Hermes --scope user --dry-run
python3 scripts/install_skill.py --clients Hermes --scope user --replace
```

El reemplazo se prepara y verifica antes de mover el destino; intenta restaurar instalaciones previas si falla. No pisa carpetas ajenas ni repositorios de juegos. El usuario sigue controlando el acceso a los servidores MCP.

## Claude Desktop: importación por ZIP

Desde **Customize → Skills → + → Create skill → Upload a skill**, seleccioná el archivo `Aseprite_MasterSkill_v4.0_Claude_Desktop.zip` incluido como descarga separada en la entrega. El ZIP tiene raíz `aseprite-master-skill/SKILL.md`, no archivos sueltos. Habilitá la skill y configurá el MCP Malloy local por separado en Claude Desktop. **La subida no concede acceso automático al Aseprite instalado en Windows**. Claude Code usa `.claude/skills` y no necesita esta carga de la interfaz.

## Generar configuraciones MCP por cliente (revisión manual)

Con un checkout local **inspeccionado** de Malloy y rutas verdaderas de Aseprite y del workspace:

```powershell
python .\scripts\generate_mcp_configs.py --checkout 'C:\Tools\aseprite-mcp' --aseprite-exe 'C:\Program Files\Aseprite\Aseprite.exe' --workspace 'C:\Art\AsepriteWorkspace' --output 'C:\Art\mcp-snippets'
```

Genera **cinco fragmentos** (`claude-desktop.mcp.json`, `codex.mcp.toml`, `antigravity.mcp.json`, `opencode.mcp.json`, `hermes.mcp.yaml`). **No modifica configuraciones reales.** También se incluyen ejemplos con rutas claramente inválidas en `clients/mcp-examples/`, para inspeccionar los cinco formatos. Integrá solamente la entrada del servidor Malloy en la config que ya tenga cada app. Consultá [`references/client-mcp-configuration.md`](references/client-mcp-configuration.md) para ubicaciones, resolución de problemas y pruebas de conexión.

Para instalación del MCP por checkout, la forma documentada es `uv --directory <checkout> run aseprite-mcp`, usando `ASEPRITE_PATH` y `ASEPRITE_MCP_WORKSPACE`. Esta ruta no necesita otro servidor artístico y mantiene el control del código que se ejecuta. **El archivo de cada host es distinto**: Antigravity y Claude Desktop usan `mcpServers`; Codex `mcp_servers`; OpenCode `mcp.servers`; Hermes `mcp_servers` en YAML.

## Invocación

| Cliente | Modo de activar |
| --- | --- |
| Codex Desktop | `$aseprite-master-skill` o pedido natural |
| Claude Desktop | Pedir que use el skill importado en Customize; activar en la UI |
| Claude Code | `/aseprite-master-skill` |
| Antigravity | `/aseprite-master-skill` o invocación automática |
| OpenCode | `@aseprite-master-skill` o invocación automática |
| Hermes | `/aseprite-master-skill` |
| Otro MCP host | Leer `clients/generic/AGENT_INSTRUCTIONS.md` como fallback; no afirmar integración nativa |

**Primer encargo aconsejado:** un sprite original, una animación idle y walk y un pequeño tileset, conservando `.aseprite`, con previews visuales 1x, controles de paleta y exportación a `godot4`, `unity6` o `both`. El motor sólo cuenta como verificado si el editor importó y reprodujo el resultado.

## Pruebas locales reproducibles

```powershell
python -m pip install -r .\scripts\requirements.txt
python .\scripts\verify_skill.py
python -m unittest discover -s tests -v
python .\scripts\check_client_capabilities.py --report .\templates\client-capability-report.json
```

El reporte de capacidades es **autodeclarado**, no un handshake MCP; no certifica un editor, modelo con visión ni runtime. `verify_skill.py` valida estructura estática, mientras que los tests usan fixtures y temporales. El test real de extremo a extremo debe ejecutarse **en cada aplicación** con el MCP y Aseprite disponibles. No se realizó aquí.

## Estructura

- `SKILL.md`: instrucciones esenciales, activación progresiva y gates.
- `references/production-workflow.md`: pipeline artístico común P0-P8.
- `references/client-compatibility.md`, `client-mcp-configuration.md`, `client-runtime-gates.md`, `local-models-and-portability.md`, `client-security.md`: host portable.
- `references/godot-export.md`, `unity-6-export.md`, `cross-engine-parity.md`: integración independiente de motores.
- `references/snes-hd-style.md`, `eastward-cinematic-style.md`, `art-direction.md`, `character-animation.md`, `tiles-biomes.md`, `portfolio-consistency.md`: diseño y producción artística.
- `references/style-profiles.md`: perfiles SNES clásico / SNES premium / HD-2D con presupuestos y su origen; `references/pgf-workflow.md`: generadores PGF, coherencia vistas-clips y límites.
- `scripts/install_skill.py`: instalador transaccional multiplataforma. `install.ps1`: wrapper Windows.
- `scripts/generate_mcp_configs.py`: fragmentos de configuración MCP sin escritura de settings.
- `scripts/validate_assets.py`, `audit_malloy_checkout.py`, `audit_unity_project.py`: validación del pipeline heredada.
- `scripts/check_client_capabilities.py`: validador de autodeclaración, no prueba online.
- `reviews/`: informes de auditoría y revisiones de dirección de arte/arquitectura.

## Compatibilidad y verificación

Esta v4 está auditada estáticamente y tiene tests automatizados. **No garantiza que una app tenga instalado Malloy**, que soporte imágenes MCP o que un modelo local pueda generar pixel art profesional. La documentación oficial y el runtime de cada cliente prevalecen sobre cualquier ejemplo. La integración estética sólo se declara aprobada tras revisión visual real de los assets.
