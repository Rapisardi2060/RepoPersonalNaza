# Skill: Recrear Control Tower de Seguimiento

Usá este prompt directamente con Claude Code para generar un dashboard HTML de seguimiento de compromisos anuales, similar al Control Tower OD Cross 2026.

---

## Prompt base (copiar y pegar)

```
Generá un HTML standalone de Control Tower para seguimiento de compromisos anuales.

## Estructura general
- Header con branding MP (fondo #FFE600, borde inferior #F0C000)
- Dos tabs de navegación (barra #2B2B2B): "Tracks" y "Changelog"
- Design tokens MP: yellow #FFE600, blue #3483FA, green #00A650, red #F23D4F, orange #FF7733

## Tab "Tracks"
### Sección Resumen
- Toggles All / Q1 / Q2 / Q3 / Q4 para filtrar el resumen
- Barra de status global: cards clickeables con conteo y % para cada status (On Track, Done, Delay, Warning, Postponed, Not Started, Adelantado). Color por status: verde/azul/rojo/amarillo/gris/gris-claro/violeta
- Grid de cards "Por Milestone": una card por grupo, colapsable, con barras de progreso por status
- Grid de cards "Por Track": igual por sub-milestone, toggle para mostrar/ocultar sección

### Tabla de Detalle
- Tabs Q All / Q1 / Q2 / Q3 / Q4 encima de la tabla
- Filtros: Milestone (select), Status (select), Buscar (text input), botón Limpiar
- Columnas: Status | Año | Q | Milestone | Track / Tarea | New ETA | Comments | Acciones
- Status: badge coloreado + select inline editable (click para editar)
- New ETA: select inline (Q1/Q2/Q3/Q4/TBD/—)
- Comments: textarea inline editable (click para editar)
- Track / Tarea y Milestone: input inline editable (click para editar)
- Acciones: botón eliminar (aparece al hover sobre la fila)
- Colores de fila por status: verde-muy-claro (on-track), azul-muy-claro (done), rojo-muy-claro (delay), etc.
- Border-left de la celda Q coloreado por quarter (Q1=azul, Q2=verde, Q3=naranja, Q4=rojo)

### Panel "Agregar track"
- Botón "+ Agregar track" abre panel inline con campos: Status, Año, Quarter, Milestone, Track/Tarea, New ETA, Comments
- Milestone: select con los milestones existentes
- Botón Cancelar y Confirmar

## Tab "Changelog"
- Tabla con columnas: Fecha/Hora | Acción (Edición/Agregado/Eliminado con badge coloreado) | Campo | Track | Detalle del cambio (valor-anterior → valor-nuevo con tachado)
- Filtros: Acción (select), Buscar (text input)
- Contador de cambios + botón "Limpiar log"
- Cada edición, agregado o eliminado se registra automáticamente

## Persistencia
- Usar window.GRID.state (si está disponible) con get/set, con fallback a localStorage
- STORAGE_KEY configurable (ej: 'mi_control_tower_v1')
- Guardar: array de tracks (estado completo con overrides) + changelog
- Mostrar indicador "✓ Guardado" al guardar

## Datos iniciales (RAW)
- Array de arrays: [status, año, quarter, milestone, track, new_eta, comments]
- Cargar desde RAW si no hay estado guardado; si hay estado guardado, aplicar overrides sobre RAW (preserva tracks nuevos del usuario)

## Detalles de implementación
- HTML/CSS/JS standalone, sin dependencias externas
- Todos los eventos de edición inline deben loguear al changelog
- La tabla se re-renderiza completa en cada cambio de datos/filtro
- Los cards de resumen son clickeables y aplican filtro de status a la tabla
- Responsive: en < 900px la tabla hace scroll horizontal, los cards van a 2 columnas

Nombre del proyecto: [NOMBRE]
Milestones principales: [LISTA DE MILESTONES]
Tracks iniciales: [LISTA O "vacío — solo la estructura"]
```

---

## Customizaciones frecuentes

| Qué cambiar | Cómo especificarlo en el prompt |
|---|---|
| Nombre del proyecto | `Nombre del proyecto: "Roadmap API Credits 2026"` |
| Milestones | `Milestones: Modelo, Integración, Infraestructura, Testing` |
| Cargar tracks reales | Pegarlos como CSV o lista en el prompt |
| Sin datos iniciales | `Tracks iniciales: vacío — solo la estructura` |
| Idioma inglés | Agregar `Todo el UI en inglés` al final |
| Agregar columna "Owner" | `Agregar columna Owner (texto libre, editable inline)` |
| Columna "Sprint" en vez de "Quarter" | `Reemplazar Quarter por Sprint (valores: S1 a S6)` |

---

## Flujo recomendado con Claude Code

1. Copiar el prompt base
2. Completar `[NOMBRE]`, `[MILESTONES]` y `[TRACKS]`
3. Ejecutar con `/html-builder` para generar el archivo con diseño MP
4. Subir y compartir con `/grid-sharing:grid`

---

## Features del Control Tower original

- **Persistencia colaborativa**: `window.GRID.state` (compartido entre múltiples viewers en Grid)
- **Changelog automático**: registra cada cambio con timestamp, campo modificado y valor anterior/nuevo
- **Status editable inline**: sin modal, click directo en la tabla
- **Resumen dinámico**: se actualiza en tiempo real con cada cambio
- **Filtros combinables**: Quarter + Milestone + Status + texto libre
- **7 estados**: On Track / Done / Delay / Warning / Postponed / Not Started / Adelantado

---

_Skill generado desde Control Tower OD Cross 2026 — Grid `01KN00W0HVKT1KG060CFK585XH`_
