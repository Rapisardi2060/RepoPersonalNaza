---
name: CC Ranking — Seguimiento Claude Diario
description: Dashboard de uso de Claude Code para la campana de nrapisardi. Corre query BQ, embebe datos en template Grid y sube como doc nuevo. Para correr on-demand.
type: project
originSessionId: 9aa1b934-e7ed-445c-b2d5-fb35426b6f8a
---
## Proyecto: Seguimiento Claude Diario (CC Ranking)

Dashboard HTML que muestra métricas de uso de Claude Code para toda la campana de un manager.

### Datos clave
- **Manager LDAP:** `nrapisardi`
- **Grid doc_id último (nrapisardi toggle):** `01KQWK8GF4B53EEK62DHNNFWSP` (2026-05-05 — toggle nrapisardi + pablanco)
- **Grid doc_id pablanco standalone:** `01KRKKDGC229D0QATA15RPH6K4` (2026-05-14)
- **Grid view URL (pablanco):** https://grid.adminml.com/d/01KRKKDGC229D0QATA15RPH6K4/view
- **Template base Grid doc_id:** `01KNPQ8E2MKDRTTWY7BAZ63RW1`
- **Usuarios campana nrapisardi:** iggarcia, jgalperin, masalgado, ndcampo, nrapisardi, tgarciapluge (6 personas)
- **Campana pablanco (Patricia Blanco):** 31 usuarios — toggle en header
- **Formato toggle:** desde 2026-05-05, el CC Ranking incluye toggle entre "mi campana" y "campana de pablanco" en el header del HTML
- **Grid update endpoint:** `POST /api/v1/documents/{doc_id}/versions` (para pisar versión sin crear doc nuevo)

### Filtros en el dashboard (desde 2026-05-15)
- **Filtro Líder:** dropdown que filtra por sub-manager (BFS sobre DIRECT_MANAGER)
- **Filtro Persona:** input libre por nombre o LDAP
- **Multi-campana:** `--manager LDAP` para cualquier manager raíz
- **Mes dinámico:** los botones de período se actualizan automáticamente según los datos (Mayo 2026 = init por defecto)

### Grid doc_id nrapisardi con filtros
- **2026-05-15:** `01KRPH7RSK014SAQ2QAQ0HZMKW` (6 usuarios, Abr+May, filtros líder+nombre)

### Cómo correr
```bash
python PROJECTS/cc-ranking/run_cc_ranking.py --manager nrapisardi
python PROJECTS/cc-ranking/run_cc_ranking.py --manager pablanco
```

### Skill adjunto
El skill completo está en `PROJECTS/cc-ranking/cc_ranking_SKILL.md`. Contiene:
- Query BQ recursiva que resuelve toda la campana desde LK_MELI_PEOPLE
- Métricas: sessions, commits, edits, writes, lines added/removed, cost USD, tokens, cap info
- Tablas fuente: `BT_GENPROD_CLAUDE_CODE_USAGE_REPORT_METRICS`, `BT_GENPROD_CLAUDE_CODE_USAGE_REPORT_MODELS`, `BT_GENPROD_CODE_ASSISTANTS_CAP_ALARMS`
- Periodo: mes anterior + mes actual hasta ayer

### Flujo de ejecución
1. `bq query` desde `TOOLS/google-cloud-sdk/bin/` (cd al dir, luego `./bq`)
2. Descargar template HTML de Grid (`01KNPQ8E2MKDRTTWY7BAZ63RW1`) con fury token
3. Embeber datos JSON reemplazando `const __csvRows = ...;` en el HTML
4. Subir a Grid como nuevo doc con `POST /api/v1/documents`

### Gotchas Windows
- `bq` CLI: hacer `cd` al dir del SDK y correr `./bq` (el path absoluto con espacios falla)
- Python: usar `python` (no `python3`) en Windows
- `/tmp/` funciona en bash pero Python necesita `C:\Users\nrapisardi\AppData\Local\Temp\`

**Why:** Nazareno quiere poder regenerar este dashboard on-demand para trackear el uso de Claude Code en su equipo.
**How to apply:** Cuando diga "corré el CC Ranking", "actualizá el seguimiento Claude", o similar, ejecutar el flujo completo sin preguntar el LDAP (ya es `nrapisardi`).
