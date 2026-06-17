# repopersonalnaza — Claude Code Backup

Backup de configuraciones, memoria y proyectos de Claude Code.

## Estructura
- `memory/` — Memoria persistente del asistente
- `PROJECTS/` — Proyectos activos
- `SKILLS/` — Skills custom de este workspace
- `HTML_REPO/` — HTMLs publicados
- `DATA_CATALOG/` — Catálogo de datos
- `MCP_SETUP/` — Configuraciones de MCP servers
- `dot-claude/` — Configuraciones globales de Claude (~/.claude)
  - `CLAUDE.md` — Instrucciones globales
  - `settings.json` — Permisos y hooks
  - `skills/` — Skills instalados
  - `commands/` — Comandos custom
  - `jira-helper.py` — Script helper para Jira

## Restauracion en nuevo equipo
1. Copiar `dot-claude/` → `~/.claude/`
2. Copiar el resto → directorio de trabajo de Claude
3. Ajustar paths en `settings.json` y hooks al nuevo entorno

**Nota:** `settings.local.json.template` requiere completar los REDACTED con las credenciales reales.
