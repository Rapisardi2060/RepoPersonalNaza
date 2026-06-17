---
name: optimization-review
description: Analiza el estado actual del setup de Claude (skills, CLAUDE.md, memoria, MCPs) y genera un reporte de optimizaciones comparando contra la revisión anterior. Guarda el reporte en PROJECTS/optimization-reviews/ y envía un resumen por email.
version: 1.0.0
allowed-tools: Read, Glob, Grep, Bash, Write
---

# Optimization Review Skill

Genera un reporte periódico de optimizaciones del setup de Claude comparando el estado actual contra la revisión anterior.

---

## Step 1: Leer estado actual

### 1a. CLAUDE.md
```
Read: C:/Users/nrapisardi/.claude/CLAUDE.md
```
Identificar: reglas activas, MCPs configurados, skills con triggers, posibles conflictos o reglas desactualizadas.

### 1b. Memoria
```
Glob: C:/Users/nrapisardi/.claude/projects/c--Users-nrapisardi-CLAUDE-TOOLS/memory/*.md
Read: cada archivo encontrado
```
Identificar: memorias desactualizadas, gaps de contexto, proyectos que ya no están activos.

### 1c. Skills disponibles
```
Glob: C:/Users/nrapisardi/CLAUDE TOOLS/SKILLS/*/SKILL.md
```
Para cada skill, leer el nombre y descripción. Identificar cuáles tienen triggers en CLAUDE.md y cuáles no.

### 1d. Revisión anterior (si existe)
```
Glob: C:/Users/nrapisardi/CLAUDE TOOLS/PROJECTS/optimization-reviews/*.md
```
Leer el archivo más reciente para comparar contra el estado actual.

---

## Step 2: Análisis

Evaluar las siguientes dimensiones y asignar estado (✅ OK / ⚠️ Mejorable / ❌ Problema):

### 2a. Skills
- ¿Hay skills sin triggers en CLAUDE.md?
- ¿Hay skills nuevos agregados desde la última revisión?
- ¿Hay skills que el usuario mencionó no usar que siguen sin aclaración?

### 2b. CLAUDE.md
- ¿Hay reglas que se contradicen?
- ¿Hay secciones muy largas que podrían simplificarse?
- ¿Los triggers de MCPs (AVA, datty, Fury) están vigentes?

### 2c. Memoria
- ¿Los proyectos en project_active.md siguen activos?
- ¿Hay información del usuario que cambió?
- ¿Hay feedback_workflow rules que ya no aplican?

### 2d. Hooks
- ¿Los hooks en settings.json siguen funcionando para el uso actual?
- ¿Hay nuevos casos de uso que se beneficiarían de un hook?

### 2e. Comparación con revisión anterior
- ¿Se implementaron las recomendaciones previas?
- ¿Hay problemas recurrentes?
- ¿Qué mejoró desde la última revisión?

---

## Step 3: Generar reporte

Crear archivo en:
```
C:/Users/nrapisardi/CLAUDE TOOLS/PROJECTS/optimization-reviews/YYYY-MM-DD-review.md
```

**Formato del reporte:**

```markdown
# Optimization Review — YYYY-MM-DD

## Resumen ejecutivo
[2-3 líneas con el estado general y las oportunidades más importantes]

## Estado del setup
| Dimensión | Estado | Notas |
|-----------|--------|-------|
| Skills | ✅/⚠️/❌ | ... |
| CLAUDE.md | ✅/⚠️/❌ | ... |
| Memoria | ✅/⚠️/❌ | ... |
| Hooks | ✅/⚠️/❌ | ... |

## Oportunidades encontradas
### Alta prioridad
1. [Descripción] — [Acción recomendada]

### Media prioridad
1. [Descripción] — [Acción recomendada]

## Comparación con revisión anterior ([fecha])
- ✅ Implementado: [lista]
- ⏳ Pendiente: [lista]
- 🆕 Nuevo desde última revisión: [lista]

## Próxima revisión sugerida
[Fecha en ~2 meses]
```

---

## Step 4: Enviar email con resumen

Ejecutar PowerShell para enviar el resumen por email vía Outlook:

```bash
powershell -command "
\$outlook = New-Object -ComObject Outlook.Application
\$mail = \$outlook.CreateItem(0)
\$mail.To = 'nazareno.rapisardi@mercadolibre.com'
\$mail.Subject = 'Claude Optimization Review — [FECHA]'
\$mail.Body = '[RESUMEN_EJECUTIVO_DEL_REPORTE]

Reporte completo guardado en:
C:/Users/nrapisardi/CLAUDE TOOLS/PROJECTS/optimization-reviews/[ARCHIVO]

Para ejecutar la revisión más reciente:
/optimization-review'
\$mail.Send()
Write-Host 'Email enviado correctamente'
"
```

Si Outlook no está disponible, mostrar el resumen en consola y notificar al usuario que lo envíe manualmente.

---

## Step 5: Confirmar al usuario

Mostrar:
```
✅ Revisión completada
📄 Reporte guardado: PROJECTS/optimization-reviews/YYYY-MM-DD-review.md
📧 Email enviado a: nazareno.rapisardi@mercadolibre.com
🗓️ Próxima revisión: [fecha en 2 meses]
```
