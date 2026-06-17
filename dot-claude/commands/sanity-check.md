---
name: sanity-check
description: Auditoría bimestral del sistema Claude — inventario, diagnóstico de salud y acciones correctivas. Primera ejecución: inicializa el proyecto guiando al usuario paso a paso.
---

# SANITY CHECK — Auditoría Bimestral del Sistema Claude

## CONFIGURACIÓN DEL PROYECTO

El skill almacena los archivos del sistema en `~/.claude/sanity-check/`.

---

## PASO 0: Detección de modo

**ANTES de cualquier otra acción:**

1. Verificar si existe `~/.claude/sanity-check/SISTEMA_ESTADO_ACTUAL.md`
2. Si **NO existe** → ejecutar **MODO INIT**
3. Si **existe** → ejecutar **MODO AUDITORÍA**

---

## ══════════════════════════════════
## MODO INIT — Primera configuración
## ══════════════════════════════════

*Ejecutar solo si `~/.claude/sanity-check/` no existe o está vacío.*

### INIT 1 — Bienvenida

Presentarte como el asistente de auditoría del sistema Claude y explicar brevemente qué hace el Sanity Check:

> "El Sanity Check es una auditoría bimestral de tu entorno Claude. Revisa tus proyectos, memorias, skills y MCPs para detectar desincronizaciones, proyectos abandonados y oportunidades de mejora. Solo toma ~45 minutos cada 2 meses."

Preguntar:
1. ¿Cuál es tu nombre? (para personalizar el historial)
2. ¿En qué ruta tenés tus proyectos Claude? (ej: `~/CLAUDE TOOLS/PROJECTS/`, `~/projects/`, etc.)
3. ¿Dónde están tus memorias? (ej: `~/CLAUDE TOOLS/memory/`, `~/.claude/memory/`, etc.)

Esperar respuestas.

### INIT 2 — Crear estructura de carpetas

Crear `~/.claude/sanity-check/` y los siguientes archivos:

**`~/.claude/sanity-check/CONVENCIONES.md`**:
```markdown
# CONVENCIONES.md
*Última actualización: [FECHA HOY]*

---

## PROYECTOS

**Áreas válidas:** TRABAJO | PERSONAL | META | DATOS | INFRA

**Estados válidos:** ACTIVO | EN PAUSA | ARCHIVO | PLANTILLA

---

## MEMORIAS

**Formato archivo:** `[tipo]_[nombre].md`

**Tipos válidos:** user | feedback | project | reference

---

## REGLAS GENERALES

- Fechas siempre en formato YYYY-MM-DD
- Sin bullets anidados más de 2 niveles
```

**`~/.claude/sanity-check/DECISIONES.md`**:
```markdown
# DECISIONES.md
*Log de decisiones arquitectónicas del sistema Claude*

---

## FORMATO DE ENTRADA

```
## [YYYY-MM-DD] — [Título de la decisión]

**Decisión:** qué se decidió hacer
**Alternativas consideradas:** qué otras opciones se evaluaron
**Motivo:** por qué se eligió esta opción
**Impacto:** qué partes del sistema afecta
```

---

## [FECHA HOY] — Creación del proyecto META — Sanity Check

**Decisión:** Crear un proyecto dedicado a la meta-gestión del entorno Claude.
**Alternativas consideradas:** Auditorías ad-hoc sin proyecto dedicado.
**Motivo:** Tener un espacio explícito para auditar el sistema periódicamente.
**Impacto:** Todos los proyectos y el CLAUDE.md global son auditables desde aquí.
```

**`~/.claude/sanity-check/HISTORIAL_AUDITORIAS.md`**:
```markdown
# HISTORIAL_AUDITORIAS.md
*Registro de todas las auditorías bimestrales del sistema*

---

## FORMATO DE ENTRADA

```
## Sanity Check #N — YYYY-MM-DD

**Estado del sistema:** SALUDABLE | ATENCIÓN | CRISIS

### Hallazgos
- ...

### Acciones tomadas
- ...

### Métricas
- Proyectos activos: N
- Memorias: N
- Skills: N
- MCPs: N
- Puntuación: N/10
```

---
*(Historial vacío — primer ciclo pendiente)*
```

### INIT 3 — Crear SISTEMA_ESTADO_ACTUAL.md

Crear el archivo con la información del usuario que ya respondió, relevando el estado real del filesystem:

- Listar proyectos en la ruta indicada por el usuario
- Listar memorias en la ruta indicada
- Listar skills disponibles en `~/.claude/commands/`
- Listar MCPs configurados (leer `~/.claude/mcp_settings.json` o equivalente)
- Listar automatizaciones si el usuario las menciona

Generar el archivo:

```markdown
# SISTEMA_ESTADO_ACTUAL.md
*Última actualización: [FECHA HOY] — Setup inicial*

---

## PROYECTOS ACTIVOS

| Nombre | Área | Estado | Última revisión |
|--------|------|--------|-----------------|
| META — Sanity Check | META | ACTIVO | [FECHA HOY] |
[... completar con proyectos encontrados ...]

## PROYECTOS ARCHIVADOS

| Nombre | Área | Fecha archivo |
|--------|------|---------------|
*(ninguno aún)*

---

## MEMORIAS

| Total archivos | N |
|---|---|
| Indexados en MEMORY.md | N |
| Sin indexar | N |

---

## SKILLS ACTIVOS

| Skill | Uso principal |
|-------|---------------|
[... completar con skills encontrados en ~/.claude/commands/ ...]

---

## MCPs CONECTADOS

| MCP | Uso |
|-----|-----|
[... completar con MCPs detectados ...]

---

## AUTOMATIZACIONES

| Nombre | Frecuencia | Estado |
|--------|-----------|--------|
*(ninguna documentada aún)*

---

## MÉTRICAS

- Total proyectos activos: N
- Total proyectos archivados: N
- Total memorias: N
- Total skills: N
- Total MCPs: N
```

### INIT 4 — Confirmación

Mostrar resumen de lo creado y decir:

> "✅ Sistema inicializado. Podés ejecutar `/sanity-check` en cualquier momento para correr tu primera auditoría completa."

Preguntar si quieren correr la primera auditoría ahora o más adelante.

---

## ═══════════════════════════════════════════════════
## MODO AUDITORÍA — Protocolo de 5 fases (ejecución normal)
## ═══════════════════════════════════════════════════

*Ejecutar cuando `~/.claude/sanity-check/SISTEMA_ESTADO_ACTUAL.md` ya existe.*

Leer primero `~/.claude/sanity-check/HISTORIAL_AUDITORIAS.md` para determinar el número del ciclo actual (último ciclo + 1).

---

### ⏱️ FASE 0 — BRIEFING RÁPIDO (5 min)

Hacer estas 3 preguntas antes de continuar:

1. ¿Ha habido cambios grandes en tu vida o trabajo desde el último Sanity Check que deba considerar?
2. ¿Hay algo específico que te haya molestado o frustrado de tu sistema Claude en los últimos 2 meses?
3. ¿Hay proyectos nuevos que hayas creado sin documentar en el sistema?

**No avanzar sin recibir respuestas.**

---

### 🔍 FASE 1 — INVENTARIO ACTUALIZADO (10 min)

Leer `~/.claude/sanity-check/SISTEMA_ESTADO_ACTUAL.md` y relevar el estado real del filesystem en paralelo:

**Relevar simultáneamente:**
- Proyectos en la ruta configurada por el usuario → comparar contra tabla de SISTEMA_ESTADO_ACTUAL
- Memorias en la ruta configurada → comparar total de archivos vs MEMORY.md (o equivalente)
- Skills en `~/.claude/commands/` → comparar contra tabla de skills
- MCPs configurados → comparar contra tabla de MCPs
- `git status --short` en el root del workspace (si existe repo) → identificar archivos tracked borrados del disco
- Archivos sueltos en el root del workspace → identificar HTMLs, SQLs, scripts sin clasificar
- Carpeta `ARCHIVE/` o equivalente → verificar que proyectos declarados como archivados estén físicamente allí
- Para cada automatización documentada: leer las últimas 20 líneas de su log y verificar fallos silenciosos
- `.gitignore` → verificar que cubre los artefactos temporales actuales

**Generar tabla comparativa:**

| Elemento | En SISTEMA_ESTADO_ACTUAL | Estado real | Diferencia |
|----------|--------------------------|-------------|------------|
| Proyecto X | ACTIVO | Encontrado | ✅ OK |
| Proyecto Y | No documentado | Encontrado | ⚠️ Falta |
| ... | ... | ... | ... |

Marcar claramente todo lo que haya cambiado.

---

### 🩺 FASE 2 — DIAGNÓSTICO DE SALUD (15 min)

Evaluar el sistema contra estas métricas. Asignar semáforo a cada una:

🟢 SALUDABLE | 🟡 ATENCIÓN | 🔴 CRÍTICO

**Criterios:**

| Área | Métrica | Umbral 🟢 | Umbral 🟡 | Umbral 🔴 |
|------|---------|-----------|-----------|-----------|
| Proyectos | Sin revisión | < 2 meses | 2-3 meses | > 3 meses |
| Proyectos | No documentados | 0 | 1-2 | 3+ |
| Memorias | Huérfanas (no en MEMORY.md) | 0 | 1-3 | 4+ |
| Memorias | Contradicciones detectadas | Ninguna | Sospecha | Confirmada |
| Skills | No documentados en estado | 0 | 1-5 | 6+ |
| MCPs | No documentados | 0 | 1 | 2+ |
| Automatizaciones | Con fallos silenciosos | 0 | 1 | 2+ |
| Archivos sueltos | Sin clasificar en root | 0 | 1-3 | 4+ |
| ARCHIVE | Proyectos pendientes de mover | 0 | 1 | 2+ |

**Producir Scorecard:**

| Área | Métrica | Estado | Evidencia |
|------|---------|--------|-----------|
| ... | ... | 🟢/🟡/🔴 | ... |

**PUNTUACIÓN GENERAL DEL CICLO: N/10**
*(Cada 🔴 resta 2 puntos, cada 🟡 resta 1 punto del máximo de 10)*

---

### 🔧 FASE 3 — ACCIONES CORRECTIVAS (10 min)

Para cada elemento en 🟡 o 🔴, generar una acción específica y accionable:

| # | Acción | Elemento | Urgencia | Tiempo est. |
|---|--------|----------|----------|-------------|
| 1 | Archivar proyecto X | Proyecto X | 🔴 Alta | 2 min |
| 2 | Actualizar memoria sobre Y | Memoria Y | 🟡 Media | 5 min |

**Agrupar en 3 bloques:**
- 🚀 **AHORA** (hacer hoy, < 15 min total)
- 📅 **ESTA SEMANA** (requieren más reflexión)
- 💭 **PRÓXIMO CICLO** (ideas para el futuro)

Ejecutar las acciones del bloque 🚀 AHORA directamente (con confirmación del usuario para cada una si hay riesgo de pérdida de datos).

---

### 📈 FASE 4 — RETROSPECTIVA DEL CICLO (5 min)

Leer `~/.claude/sanity-check/HISTORIAL_AUDITORIAS.md` y comparar con el ciclo anterior:

1. ¿La puntuación mejoró, empeoró o se mantuvo?
2. ¿Las acciones del ciclo anterior se ejecutaron?
3. ¿Hay patrones que se repiten ciclo a ciclo?
4. Una recomendación concreta para que el próximo ciclo sea mejor.

---

### 📝 FASE 5 — ACTUALIZACIÓN DE DOCUMENTOS (5 min)

Actualizar directamente los siguientes archivos:

**`~/.claude/sanity-check/HISTORIAL_AUDITORIAS.md`** — agregar entrada del ciclo actual:

```markdown
## Sanity Check #N — [FECHA]

**Estado del sistema:** [SALUDABLE | ATENCIÓN | CRISIS]

### Hallazgos
- [hallazgo 1]
- [hallazgo 2]

### Acciones tomadas
- [acción ejecutada 1]
- [acción ejecutada 2]

### Métricas
- Proyectos activos: N
- Proyectos archivados: N
- Memorias: N
- Skills: N
- MCPs: N
- Puntuación: N/10

### Pendientes para el próximo ciclo
- [pendiente 1]
```

**`~/.claude/sanity-check/SISTEMA_ESTADO_ACTUAL.md`** — actualizar con el inventario vigente relevado en Fase 1.

**Memorias relevantes** — aplicar cambios identificados en Fase 3 (crear, actualizar o eliminar memorias según corresponda).

---

### ✅ CIERRE

Terminar con este resumen ejecutivo:

```
🧠 SANITY CHECK #N COMPLETADO
━━━━━━━━━━━━━━━━━━━
📅 Fecha: [FECHA]
⏱️ Duración: ~X minutos
📊 Puntuación: N/10
🔴 Críticos resueltos: N
🟡 Mejoras identificadas: N
🚀 Acciones inmediatas ejecutadas: N
📅 Próximo Sanity Check sugerido: [FECHA + 2 MESES]
━━━━━━━━━━━━━━━━━━━
```

---

## NOTAS PARA EL SKILL

- Responder siempre en español, sin importar el idioma del usuario
- No avanzar entre fases sin confirmación explícita del usuario
- Si el usuario interrumpe el proceso, guardar el progreso en HISTORIAL con estado `INCOMPLETO`
- Las fechas siempre en formato YYYY-MM-DD
- Ejecutar las acciones del bloque 🚀 AHORA dentro de la misma sesión, salvo que el usuario indique lo contrario
