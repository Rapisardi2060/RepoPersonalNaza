---
name: pre-compact
description: >-
  Verificación inteligente antes de ejecutar /compact. Analiza la conversación
  actual para detectar contexto valioso no guardado, chequea memoria desactualizada,
  cambios git pendientes y TODOs sin resolver. Presenta un diagnóstico y ejecuta
  las optimizaciones necesarias antes de que el usuario corra /compact.
  Usar SIEMPRE antes de /compact para no perder contexto valioso.
version: 1.0.0
allowed-tools: Read, Glob, Grep, Bash, Write, TodoWrite
---

# Pre-Compact Check

Antes de comprimir el contexto de la conversación, verificar que no se pierda información valiosa.

---

## Step 1 — Chequeos rápidos en paralelo

Correr estos 4 chequeos simultáneamente:

### 1a. Git status (cambios sin commitear)
```bash
cd "C:/Users/nrapisardi/CLAUDE TOOLS" && git status --short && git diff --stat HEAD 2>/dev/null | tail -5
```

### 1b. Memoria — antigüedad y cobertura
```
Read: C:/Users/nrapisardi/CLAUDE TOOLS/memory/MEMORY.md
```
Evaluar:
- ¿Hay memorias con más de 14 días sin actualizar que podrían estar desactualizadas?
- ¿La conversación actual generó aprendizajes sobre el usuario, feedback o proyectos que **no** están en ninguna memoria?

### 1c. TODOs activos en la conversación
Revisar la conversación completa y detectar:
- Tareas mencionadas que quedaron sin completar
- Decisiones tomadas que deberían persistir
- Errores encontrados y sus soluciones (que podrían ser feedback útil)
- Nombres de archivos, paths, IDs o URLs nuevos mencionados en la conversación

### 1d. Estado de archivos clave
```bash
cd "C:/Users/nrapisardi/CLAUDE TOOLS" && git diff --name-only 2>/dev/null
```
Verificar si hay archivos en `memory/` o `PROJECTS/` modificados pero no commiteados.

---

## Step 2 — Diagnóstico

Construir un diagnóstico con este formato:

```
## Pre-Compact Check — [fecha hora]

### Estado general
[LISTO PARA COMPACT / REVISAR ANTES / ACCIÓN REQUERIDA]

### Chequeos
| Check | Estado | Detalle |
|-------|--------|---------|
| Git   | ✅/⚠️/❌ | N archivos sin commitear |
| Memoria | ✅/⚠️/❌ | X memorias, última actualización hace N días |
| Contexto valioso | ✅/⚠️/❌ | [qué se encontró o no] |
| TODOs pendientes | ✅/⚠️/❌ | N items abiertos |

### Hallazgos (si hay)
[Lista de cosas concretas que se perderían con /compact sin acción previa]
```

---

## Step 3 — Acciones recomendadas

Para cada problema encontrado, preguntar al usuario si desea ejecutar la acción o hacerlo automáticamente:

### Si hay cambios git sin commitear:
```bash
cd "C:/Users/nrapisardi/CLAUDE TOOLS" && git add memory/ PROJECTS/ && git -c gpg.program="" commit --no-gpg-sign -m "pre-compact: guardar estado [$(date +%Y-%m-%d %H:%M)]" 2>/dev/null
```

### Si hay contexto valioso no guardado en memoria:
- Identificar qué tipo de memoria corresponde (user / feedback / project / reference)
- Proponer el contenido exacto de la memoria nueva o actualización
- **Preguntar al usuario si confirma** antes de escribir
- Si confirma, escribir la memoria y actualizar `MEMORY.md`

### Si hay TODOs sin resolver:
- Listar los items pendientes claramente
- Preguntar al usuario si desea continuar con ellos antes del compact o si está OK descartarlos

### Si hay memorias desactualizadas:
- Indicar cuáles están potencialmente stale
- Preguntar si se deben verificar/actualizar antes de compactar

---

## Step 4 — Veredicto final

Mostrar el resultado final:

```
## Veredicto

[Si todo OK]:
✅ Todo en orden. Podés correr /compact con confianza.
   - Git: commiteado
   - Memoria: actualizada
   - Contexto: sin pérdidas detectadas

[Si hay pendientes no resueltos]:
⚠️ Hay [N] items pendientes que no se resolvieron.
   Si corrés /compact ahora, se perderá:
   - [lista]

   ¿Querés continuar de todos modos? (sí = corré /compact, no = resolvamos primero)

[Si hay acción crítica no realizada]:
❌ Hay cambios sin guardar / memoria crítica sin persistir.
   Recomiendo resolver esto antes de compactar.
```

---

## Notas de comportamiento

- **No ejecutar acciones destructivas** sin confirmación explícita del usuario
- **El commit git es automático** si el usuario no dice lo contrario (es reversible y beneficioso)
- **Las memorias nuevas requieren confirmación** del usuario antes de escribirse
- Si el usuario dice "igual compact" o "no importa", mostrar el veredicto y dejar que el usuario corra `/compact` manualmente
- Este skill NO ejecuta `/compact` — solo prepara el terreno. El usuario lo corre cuando está listo.
