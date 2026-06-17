# Data Catalog & BigQuery Skills — Guía Completa

> Última actualización: Feb 2026
> Archivos de referencia: `data-catalog/SKILL.md` | `bigquery-meli/SKILL.md`

---

## 1. Overview del Sistema

Hay **dos skills encadenados** para consultar datos en BigQuery:

```
[Usuario pregunta]
     → /data-catalog   (descubre tablas + valida schema)
     → /bigquery-meli  (genera SQL + ejecuta)
     → [Resultados]
```

**Regla crítica:** `bigquery-meli` NO puede operar sin que `data-catalog` haya validado primero las tablas y sus schemas. No se puede saltear el primer skill.

---

## 2. Skill: `/data-catalog`

### Qué hace
Descubre qué tablas en BigQuery son más relevantes para una pregunta de negocio, valida su salud, y entrega schemas listos para ser consultados.

### Requisitos técnicos
| Componente | Detalles |
|---|---|
| **MCP requerido** | `mcp-datty` — BLOQUEANTE. Sin él el skill no puede correr |
| **Instalación MCP** | `claude mcp add https://datty-mcp.melioffice.com/mcp --transport http` |
| **API de inventario** | `https://gov-prod-data-artifact-inventory.melioffice.com/inventory/artifacts` |
| **BigQuery MCP** | `bigquery-meli` (para ejecución). Si no está disponible, solo puede hacer discovery |

### Flujo de pasos

```
Paso 0 → Verificar que mcp-datty esté disponible (BLOQUEANTE)
Paso 1 → Refinar query del usuario + llamar Datty (límite inicial: 3 resultados)
Paso 2 → Filtrar por salud (VERDE = OK, AMARILLO = solo exploratorio)
Paso 2.5 → Ofrecer exploración de lineage (opcional)
Paso 3 → Seleccionar tablas finales y confirmar con usuario
Paso 4 → Obtener schema completo via API de inventario
Paso 5 → Presentar resultados al usuario
Paso 6 → Refinar intención analítica (qué medir, período, agrupación)
Paso 7 → Pasar contexto completo a bigquery-meli
Paso 8 → Si faltan columnas: buscar tabla adicional para JOIN
Paso 9 → (Opcional) Info organizacional via meli-directory-mcp
```

### Cómo refinar queries antes de llamar a Datty

El skill SIEMPRE refina la query original antes de pasarla al MCP:

| Query original | Query refinada |
|---|---|
| "quiero analizar pagos de la última semana" | "payment transactions data" |
| "deploys de 8 a 23 de apps críticas en enero" | "deploys aplicaciones criticas fury" |
| "usuarios activos del mes pasado en Argentina" | "usuarios activos argentina" |

**Regla:** eliminar fechas, palabras conversacionales y filler. Mantener el contexto de negocio.

### Salud de tablas (semáforo)
- 🟢 **VERDE**: apta para uso operacional y analítico
- 🟡 **AMARILLO**: solo análisis exploratorio, con advertencias explícitas
- 🔴 Cualquier otro estado: NO recomendar

### Paths de acceso BigQuery
Todas las tablas se acceden a través de la capa WHOWNER:
```
meli-bi-data.WHOWNER.<NOMBRE_TABLA>
```

### Lineage (opcional)
```sql
-- Fuentes upstream (de dónde viene la data)
SELECT FROM_ARTIFACT_NAME, FROM_ARTIFACT_TYPE
FROM `meli-bi-data.WHOWNER.LK_DL_LINEAGE_RELATIONSHIPS`
WHERE TO_ARTIFACT_NAME = '<tabla>' AND DELETED_RELATION_FLAG = FALSE;

-- Consumidores downstream (quién usa la tabla)
SELECT TO_ARTIFACT_NAME, TO_ARTIFACT_TYPE
FROM `meli-bi-data.WHOWNER.LK_DL_LINEAGE_RELATIONSHIPS`
WHERE FROM_ARTIFACT_NAME = '<tabla>' AND DELETED_RELATION_FLAG = FALSE;
```

---

## 3. Skill: `/bigquery-meli`

### Qué hace
Recibe tablas y schemas validados por `data-catalog`, genera SQL seguro y eficiente, pide aprobación al usuario, y ejecuta la query.

### Requisitos técnicos
| Componente | Detalles |
|---|---|
| **Tablas validadas** | DEBEN venir de data-catalog. No hace discovery propio |
| **Proyecto de billing** | Por defecto: `meli-bi-data` |
| **Timezone** | UTC-4 por defecto en todas las tablas |
| **Forbidden** | `SELECT *`, `INFORMATION_SCHEMA`, ejecutar sin aprobación del usuario |

### Regla especial para tablas BT_
Cualquier tabla que empiece con `BT_` **DEBE incluir filtro de partición por fecha**. El skill pregunta interactivamente si no lo tiene.

Opciones de fecha disponibles:
- Último día
- Mes actual
- Últimos 30 días *(recomendado)*
- Rango personalizado

### Template de SQL generado
```sql
-- Intent: [resumen del objetivo]
-- Tables: [lista de tablas]
-- Generated at: [timestamp]

SELECT
  [columnas específicas]
FROM `meli-bi-data.WHOWNER.[tabla]`
WHERE [filtro_particion_si_BT_]
  AND [otros filtros]
GROUP BY ...
ORDER BY ...
LIMIT 100;
```

### Checklist de validación automática
- [ ] Path WHOWNER usado
- [ ] Sin SELECT *
- [ ] LIMIT presente
- [ ] BT_ tienen filtro de partición/fecha
- [ ] Join keys presentes en multi-tabla
- [ ] Columnas existen en el schema validado

### Ejecución via bq CLI
```bash
bq query \
  --use_legacy_sql=false \
  --format=json \
  --max_rows=1000 \
  --project_id="meli-bi-data" \
  --label=origin:bigquery-meli \
  "[SQL GENERADO]"
```

### Presentación de resultados
- ≤ 20 filas → tabla Markdown
- > 20 filas → top 20 + opción de descargar CSV/JSON
- Siempre muestra: filas retornadas, tiempo de ejecución, bytes procesados, costo estimado

---

## 4. Catálogo de Tablas — Resumen

**Total:** 4,201 tablas en `meli-bi-data.WHOWNER`
**Archivo completo:** `data_catalog_tables.csv` (en esta misma carpeta)

### Categorías principales

| Prefijo | Tipo | Cantidad | Descripción |
|---|---|---|---|
| `BT_MP_*` | Transaccional | 1,834 | MercadoPago — operaciones, pagos, sellers, products |
| `LK_MP_*` | Lookup/Dimensión | 991 | MercadoPago — tablas de referencia y dimensiones |
| `DM_MP_*` | Data Mart | 505 | MercadoPago — tablas agregadas para dashboards |
| `BT_CCARD_*` | Transaccional | 279 | Tarjeta de Crédito — transacciones, cuentas, compras |
| `BT_CRD_*` | Transaccional | 261 | MercadoCrédito — préstamos, scoring, Mar Abierto |
| `DM_CRD_*` | Data Mart | 171 | MercadoCrédito — métricas agregadas de créditos |
| `LK_CRD_*` | Lookup/Dimensión | 36 | MercadoCrédito — tablas de referencia |
| `DM_MPRC_*` | Data Mart | 33 | Risk & Collections |
| `LK_MPB_*` | Lookup/Dimensión | 28 | MercadoPago Brasil |

### Convención de prefijos por tipo de tabla

| Prefijo | Significado | Requiere partición de fecha |
|---|---|---|
| `BT_` | Business Table (transaccional, granular) | ✅ SÍ — obligatorio |
| `LK_` | Lookup Table (dimensión, referencia) | ❌ NO |
| `DM_` | Data Mart (agregado, listo para dashboard) | ❌ NO (generalmente) |

---

## 5. Tablas Relevantes para Open Data / BNPL / Créditos

Selección de tablas de interés para análisis de Consumer Finance:

| Tabla | Tipo | Descripción |
|---|---|---|
| `DM_MP_CRD_OPEN_DATA_DASHBOARD` | DM | Métricas CC para tablero Open Data — tráfico, encendidos, originaciones Mar Abierto |
| `DM_MP_CCARD_OPEN_DATA_DASHBOARD` | DM | Métricas TC para tablero Open Data Dashboard |
| `DM_MP_FREE_FINANCING_BNPL` | DM | Dashboard Free Financing BNPL — granularidad usuario |
| `DM_MP_FREE_FINANCING_BNPL_AGG` | DM | Dashboard Free Financing BNPL — granularidad foto (agrupado) |
| `DM_MP_SEC_REPORTING_BNPL` | DM | Reporting BNPL — métricas de originación y cobranza por site |
| `BT_CRD_OM_APPLICATIONS` | BT | Solicitudes de aplicación Mar Abierto |
| `BT_CRD_PROPENSION_BNPL_SCORING` | BT | Scores de propensión a activación BNPL |
| `BT_MP_UNIFIED_ONBOARDING_BASE` | BT | Onboarding Unificado — base |
| `BT_MP_SX_OU_INITIATIVES` | BT | Seller Experience — historial de iniciativas de Onboarding Unificado |
| `BT_CRD_CSCORING_CHALLENGES_REPORT` | BT | Challenges y pasos del proceso de Credits Scoring |

---

## 6. Cómo usar estos skills en una consulta típica

### Ejemplo: Tráfico BNPL en placement de onboarding por rating

```
Usuario: "¿Cuántas solicitudes BNPL pasan por onboarding por mes, separado por rating CHA y Z?"

1. /data-catalog
   Query refinada: "BNPL onboarding placement applications traffic rating"
   → Datty retorna candidatas (ej: DM_MP_CRD_OPEN_DATA_DASHBOARD)
   → API de inventario trae schema completo con columnas
   → Verificar que existan: campo_rating, campo_placement, fecha, count

2. /bigquery-meli
   Table: DM_MP_CRD_OPEN_DATA_DASHBOARD
   Intent: "count solicitudes by month and rating where placement = onboarding"
   Metrics: COUNT(*) o campo de tráfico
   Dimensions: DATE_TRUNC(fecha, MONTH), campo_rating
   Filters: campo_placement = 'onboarding', rating IN ('CHA', 'Z')

   → Genera SQL → Pide aprobación → Ejecuta
```

---

## 7. MCPs necesarios (resumen de instalación)

```bash
# data-catalog (OBLIGATORIO)
claude mcp add https://datty-mcp.melioffice.com/mcp --transport http

# directorio organizacional (OPCIONAL)
claude mcp add people-mcp -- mcp-remote-proxy https://meli-directory-mcp.melioffice.com/mcp --transport http
```

---

*Archivos fuente: `data-catalog/SKILL.md` (v1.11.0) | `bigquery-meli/SKILL.md` (v1.10.0)*
