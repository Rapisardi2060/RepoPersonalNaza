# SANITY CHECK BIMESTRAL — EJECUCIÓN
Fecha de ejecución: [FECHA ACTUAL]
Ciclo #: [N]
Último check: [FECHA ANTERIOR]

---

## CONTEXTO
Soy Nazareno Rapisardi. Voy a ejecutar mi auditoría bimestral de
sistema Claude. Los archivos de referencia están en
`C:/Users/nrapisardi/CLAUDE TOOLS/PROJECTS/sanity-check/`.

---

## PROTOCOLO DE EJECUCIÓN

Ejecuta las siguientes fases EN ORDEN. No avances a la siguiente
fase sin mi confirmación explícita.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
### ⏱️ FASE 0 — BRIEFING RÁPIDO (5 min)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Antes de comenzar, hazme estas 3 preguntas:

1. ¿Ha habido cambios grandes en mi vida/trabajo desde
   el último Sanity Check que deba considerar?
2. ¿Hay algo específico que me haya molestado o frustrado
   de mi sistema Claude en los últimos 2 meses?
3. ¿Hay proyectos nuevos que haya creado sin documentar
   en el sistema?

Espera mis respuestas antes de continuar.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
### 🔍 FASE 1 — INVENTARIO ACTUALIZADO (10 min)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Lee el archivo SISTEMA_ESTADO_ACTUAL.md del proyecto y relevá
el estado real del filesystem:
- Todos los proyectos en `PROJECTS/` y su estado
- Memorias en `memory/` (archivos en disco vs entradas en MEMORY.md)
- Skills en `SKILLS/`
- MCPs en `MCP_SETUP/tmp-mcp-installer/default-mcps.json` **y** comparar contra MCPs activos en la sesión

También relevá (correr en paralelo):
- **`git status --short`** en el root — identificar archivos tracked que fueron borrados del disco (`D` en git status) y que podrían ser memorias o proyectos perdidos

También relevá:
- **Archivos sueltos en el root** (`ls` del root — identificar HTMLs, SQLs, scripts, o cualquier archivo que no sea `.gitignore`, `README.md`, o carpetas reconocidas)
- **ARCHIVE/ física** — verificar que los proyectos declarados como archivados en SISTEMA_ESTADO_ACTUAL estén físicamente en `PROJECTS/ARCHIVE/`
- **Automatizaciones** — para cada proyecto con scheduler, leer las últimas 20 líneas de `run_log.txt` y verificar si hubo fallos silenciosos (exit 1 sin alerta enviada)
- **`.gitignore`** — verificar que los patrones cubren los artefactos temporales actuales

Genera una tabla comparativa contra el SISTEMA_ESTADO_ACTUAL.md.
Marca todo lo que haya cambiado.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
### 🩺 FASE 2 — DIAGNÓSTICO DE SALUD (15 min)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Evalúa el sistema contra las Métricas de Salud. Para cada
métrica, asigna un semáforo:

🟢 SALUDABLE | 🟡 ATENCIÓN | 🔴 CRÍTICO

Produce un Scorecard:

| Área | Métrica | Estado | Evidencia |
|------|---------|--------|-----------|
| Proyectos | Sin revisión +3 meses | 🟡 | Proyecto X lleva 4 meses |
| Memorias | Sin contradicciones | 🟢 | Todo consistente |
| ... | ... | ... | ... |

PUNTUACIÓN GENERAL DEL CICLO: [N/10]

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
### 🔧 FASE 3 — ACCIONES CORRECTIVAS (10 min)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Para cada elemento en 🟡 o 🔴, genera una acción
específica y accionable:

| # | Acción | Elemento | Urgencia | Tiempo est. |
|---|--------|----------|----------|-------------|
| 1 | Archivar proyecto X | Proyecto X | 🔴 Alta | 2 min |
| 2 | Actualizar memoria sobre Y | Memoria Y | 🟡 Media | 5 min |

Agrupa las acciones en 3 bloques:
- 🚀 AHORA (hacer hoy, < 15 min total)
- 📅 ESTA SEMANA (requieren más reflexión)
- 💭 PRÓXIMO CICLO (ideas para el futuro)

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
### 📈 FASE 4 — RETROSPECTIVA DEL CICLO (5 min)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Compara este ciclo con el anterior (usa HISTORIAL_AUDITORIAS.md):

1. ¿La puntuación mejoró, empeoró o se mantuvo?
2. ¿Las acciones del ciclo anterior se ejecutaron?
3. ¿Hay patrones que se repiten ciclo a ciclo?
4. Una recomendación para que el próximo ciclo sea mejor

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
### 📝 FASE 5 — ACTUALIZACIÓN DE DOCUMENTOS (5 min)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Actualiza directamente los siguientes archivos:

- **HISTORIAL_AUDITORIAS.md** — agregar entrada del ciclo actual
- **SISTEMA_ESTADO_ACTUAL.md** — actualizar con inventario vigente
- **Memorias relevantes** — aplicar cambios identificados en Fase 3

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
### ✅ CIERRE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Termina con este resumen ejecutivo:

🧠 SANITY CHECK #[N] COMPLETADO
━━━━━━━━━━━━━━━━━━━━━
📅 Fecha: [FECHA]
⏱️ Duración: [X] minutos
📊 Puntuación: [N/10]
🔴 Críticos resueltos: [N]
🟡 Mejoras identificadas: [N]
🚀 Acciones inmediatas: [N]
📅 Próximo Sanity Check: [FECHA +2 MESES]
━━━━━━━━━━━━━━━━━━━━━
