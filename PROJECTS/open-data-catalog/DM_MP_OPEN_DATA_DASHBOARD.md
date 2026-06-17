# BQ_DM_MP_OPEN_DATA_DASHBOARD

### Documentación Técnica — Dashboard Open Data Consumer Credits & Credit Card

**Última actualización:** 2026-03-05
**Autor:** angzambrano
**Equipo:** DME_whcredits
**Job ID:** 374897
**Ambiente:** Producción

---

## Índice

1. [Objetivo del Proyecto](#objetivo)
2. [Arquitectura General](#arquitectura)
3. [Modelo de Negocio — Consumer Credits (CC)](#cc)
4. [Modelo de Negocio — Credit Card (TC)](#tc)
5. [Job ETL — BQ_DM_MP_OPEN_DATA_DASHBOARD](#job)
6. [Catálogo de Tablas](#catalogo)
7. [Diccionario de Métricas](#metricas)
8. [Glosario de Conceptos](#glosario)
9. [Fórmulas de Cálculo](#formulas)
10. [Evolución desde Queries Originales](#evolucion)
11. [Pendientes y Roadmap](#roadmap)
12. [Guía Operativa](#operativa)
13. [Queries de Ejemplo para Consumo](#queries)
14. [Patrones de Deduplicación](#dedup)
15. [FAQ y Gotchas](#faq)
16. [Reglas de Calidad de Datos](#calidad)
17. [Changelog](#changelog)

---

## 1. Objetivo del Proyecto

**Propósito central:** Construir un Data Mart consolidado que integre las métricas clave del funnel crediticio de **Consumer Credits (CC)** y **Credit Card (TC)** para el tablero Open Data Dashboard, abarcando tráfico, uso, encendidos, originaciones y congrats on-hold.

**Objetivo de negocio:** Proveer a los equipos de negocio una vista unificada, mensual y a nivel usuario, que permita entender la salud del embudo crediticio en los principales países de operación (Argentina, Brasil y México).

### Factores Clave

| Factor | Descripción |
| :---- | :---- |
| Visibilidad end-to-end | Cubre desde el tráfico (evaluaciones) hasta las originaciones (créditos desembolsados) |
| Cobertura regional | MLA (Argentina), MLB (Brasil), MLM (México) para CC; MLB y MLM para TC |
| Granularidad dual | Tabla detallada a nivel usuario-mes + tabla agrupada para consumo BI |
| ⭐ NUEVO FLAG_FST_CRED | Flag de primer crédito propagado en el flujo de originaciones CC |

### Preguntas que responde el sistema

- ¿Cuántos usuarios pasaron por cada etapa del funnel crediticio por mes y país?
- ¿Cuál es la tasa de conversión entre encendidos y originaciones?
- ¿Qué canales de origen (placement, channel, client) generan más tráfico aprobado?
- ¿Cuál es el perfil de riesgo (rating, NISE) de los usuarios en cada etapa?
- ¿Cuántos usuarios son de primer crédito vs. recurrentes en originaciones CC?
- ¿Cuál es el TPV originado, límites otorgados y ticket promedio por segmento?
- ¿Qué proporción de usuarios de TC provienen de Open Finance (OPF)?
- ¿Cuál es el segmento de uso (primer mes, fuera del primer mes, sin uso)?

---

## 2. Arquitectura General

### Visión General

- **1 Job principal** con **15 steps** de BigQuery
- **2 productos** cubiertos: Consumer Credits (CC) y Credit Card (TC)
- **Países objetivo:** MLB (Brasil) y MLM (México). MLA (Argentina) es una iteración futura pero ya está incorporado parcialmente en algunas métricas de CC.
- **6 dimensiones de análisis** por producto: Tráfico, Uso, Encendidos Totales, Originaciones, Encendidos MA, Congrats On-Hold
- **3 tablas de salida:** 2 tablas detalladas (CC y TC) + 1 tabla agrupada (GROUP)
- **Consumo final:** Power BI (desarrollo a cargo de **ycostilla**)
- **Sin dependencias upstream ni downstream** — Job independiente
- **Proyecto SBOX:** pdme000091-2wi4ujuj28p-furyid (datasets TBL. y STG.) — acceso restringido al equipo
- **Vistas públicas:** Las tablas TBL se publicaron como vistas en meli-bi-data.WHOWNER para consumo general

> ℹ️ **Nota sobre cobertura de países:** El pedido original del tablero se acota a **MLB y MLM**. MLA se incorporó anticipadamente en métricas CC (Tráfico, Uso, Encendidos Totales, Originaciones, Encendidos MA) para facilitar su activación futura sin requerir cambios de código. En TC, el Tráfico de MLM aún no está disponible por limitación de la tabla fuente y queda para una siguiente iteración.

### Orden de Ejecución

| # | Step | Producto | Descripción | Tabla STG de Salida |
| :---- | :---- | :---- | :---- | :---- |
| 1 | CC - TRACKS | CC | Congrats On-Hold CC (Open Finance) | STG.TABLERO_MA_CC_CONGRATS_ONHOLD |
| 2 | TC TRACKS | TC | Congrats On-Hold TC (Open Finance) | STG.TABLERO_MA_TC_CONGRATS_ONHOLD |
| 3 | CC - Tráfico | CC | Evaluaciones/aplicaciones CC Mar Abierto | STG.TABLERO_MA_CC_TRAFICO |
| 4 | TC - Tráfico | TC | Evaluaciones/aplicaciones TC (Denominator) | STG.TABLERO_MA_TC_TRAFICO_V2 |
| 5 | CC - Uso | CC | Aprobados CC con detalle de adopción y TPV | STG.TABLERO_MA_CC_USO |
| 6 | TC - Uso | TC | Aprobados TC con emisión, primer consumo, TPV | STG.TABLERO_MA_TC_USO |
| 7 | CC - Encendidos Totales | CC | Propuestas CC activas (Prescored + Open Market) | STG.TABLERO_MA_CC_ENCENDIDOS_TOTALES |
| 8 | TC - Encendidos Totales | TC | Propuestas TC activas (Full/Micro, OPF) | STG.TABLERO_MA_TC_ENCENDIDOS_TOTALES |
| 9 | CC - Originaciones y NCU Totales | CC | Créditos desembolsados CC con adoption bucket | STG.TABLERO_MA_CC_ORIGINACIONES_TOTALES |
| 10 | TC - Originaciones Totales | TC | Compras TC con tipo oferta y OPF | STG.TABLERO_MA_TC_ORIGINACIONES_TOTALES |
| 11 | CC - Encendidos MA | CC | Aprobados CC Mar Abierto con propuesta y scoring | STG.TABLERO_MA_CC_ENCENDIDOS_MA |
| 12 | TC - Encendidos MA | TC | Aprobados TC Mar Abierto con propuesta y scoring | STG.TABLERO_MA_TC_ENCENDIDOS_MA_V3 |
| 13 | JOIN CC | CC | Consolida 6 STGs CC → inserta en TBL CC | STG.TABLERO_MA_CC_CONSOLIDADO → TBL.DM_MP_CRD_OPEN_DATA_DASHBOARD |
| 14 | JOIN TC | TC | Consolida 6 STGs TC → inserta en TBL TC | STG.TABLERO_MA_TC_CONSOLIDADO → TBL.DM_MP_CCARD_OPEN_DATA_DASHBOARD |
| 15 | GROUP | Ambos | Agrupación dimensional desde TBL CC + TBL TC | STG.DM_MP_OPEN_DATA_GROUPED_STG → TBL.DM_MP_OPEN_DATA_GROUPED |

### Configuración del Job

| Propiedad | Valor |
| :---- | :---- |
| **Schedule** | Mensual, día 1 de cada mes a las 07:00 (GMT-4) |
| **Timeout** | 10 horas |
| **Schedule activo** | Sí |
| **Ejecución concurrente** | No |
| **Dependencias** | Ninguna (job independiente) |
| **Parámetros** | DATE_FROM / DATE_TO (automáticos vía DataFlow) |

> ⚠️ **Nota sobre fechas:** Todos los steps calculan el rango de reproceso como:
> - DATE_FROM = primer día del mes anterior al parámetro
> - DATE_TO = último día del mes anterior al parámetro

---

## 3. Modelo de Negocio — Consumer Credits (CC)

### Disponibilidad por País

| País | Site | Tráfico | Uso | Encendidos Tot. | Originaciones | Encendidos MA | Congrats OH |
| :---- | :---- | :---- | :---- | :---- | :---- | :---- | :---- |
| Brasil | MLB | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| México | MLM | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Argentina | MLA | ✓* | ✓* | ✓* | ✓* | ✓* | ✗ |

### Características Principales

- **Producto:** Créditos de consumo personales (Consumer Credits)
- **Flujos rastreados:** OPEN_SEA, OPEN_MARKET_CONSUMER
- **Subtipos de crédito:** CRD_CREDIT_TYPE = 'CONSUMER' y CRD_CREDIT_SUBTYPE = 'CONSUMER'
- **Estados excluidos:** CANCELLED, ANNULLED (en originaciones); started, error (en tráfico)
- **Granularidad:** 1 fila = 1 usuario × 1 mes × 1 site

### Etapas del Funnel CC

| Etapa | Fuente principal | Descripción | Campos clave |
| :---- | :---- | :---- | :---- |
| **Tráfico** | BT_CRD_OM_APPLICATIONS | Evaluaciones de aplicaciones en Mar Abierto | STATUS, FLOW_RESOLUTION, SOURCE_*, RATING, NISE, motivo, check_linea |
| **Uso** | BT_CRD_OM_APPLICATIONS + BT_MP_CREDITS_PROPOSAL_HIST + BT_MP_CREDITS_CREDIT_DETAIL | Aprobados con primera propuesta y primer crédito | flag_adoption_30d, TPV_SEGMENT, tpv_originado, limite |
| **Encendidos Totales** | BT_MP_CREDITS_PROPOSAL_DETAIL | Propuestas activas de CC | CRD_OFFER_TYPE (OPEN_MARKET / PRESCORED) |
| **Originaciones** | BT_MP_CREDITS_CREDIT_DETAIL | Créditos efectivamente desembolsados | ⭐ FLAG_FST_CRED, CRD_OFFER_TYPE, ADOPTION_BUCKET, TPN, TPV |
| **Encendidos MA** | BT_CRD_OM_APPLICATIONS + BT_MP_CREDITS_PROPOSAL_HIST | Aprobados de Mar Abierto con detalle de propuesta | CRD_PROP_MODALITY_ID, monto_linea, CRD_SCORE, CRD_MODEL |
| **Congrats On-Hold** | BT_CRD_NAV_PATHFINDER | Usuarios que llegaron a congrats de Open Finance | CUS_CUST_ID, TIM_MONTH (solo presencia) |

### ⭐ Adoption Bucket (Originaciones CC)

| Bucket | Tipo Oferta | Días entre propuesta y crédito |
| :---- | :---- | :---- |
| OM_ADOP_30 | OPEN MARKET | ≤ 30 días |
| OM_ADOP_60 | OPEN MARKET | 31–60 días |
| OM_ADOP_90 | OPEN MARKET | 61–90 días |
| OM_ADOP_120 | OPEN MARKET | 91–120 días |
| OM_ADOP_+120 | OPEN MARKET | > 120 días |
| PS_ADOP_30 | PRESCORED | ≤ 30 días |
| N/A | Cualquiera | Sin propuesta o sin match |

---

## 4. Modelo de Negocio — Credit Card (TC)

### Disponibilidad por País

| País | Site | Tráfico | Uso | Encendidos Tot. | Originaciones | Encendidos MA | Congrats OH |
| :---- | :---- | :---- | :---- | :---- | :---- | :---- | :---- |
| Brasil | MLB | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| México | MLM | ⏳ Pendiente | ✓ | ✓ | ✓ | ✓ | ✓ |

> ⚠️ **Tráfico TC MLM — Pendiente próxima iteración:** El step TC-Tráfico parte de BT_CCARD_APPROVAL_RATE_DENOMINATOR que actualmente solo contiene datos de MLB.

### Características Principales

- **Producto:** Tarjeta de Crédito MercadoPago
- **Flujos rastreados:** flow_id LIKE '%card%'
- **Flag Open Finance (OPF):** Presente en Tráfico, Uso, Encendidos Totales, Originaciones y Encendidos MA
- **Segmento Full/Micro:** Basado en CCARD_GLOBAL_LIMIT_AMT_LC > 100 → Full; ≤ 100 → Micro
- **Granularidad:** 1 fila = 1 usuario × 1 mes × 1 site

### Etapas del Funnel TC

| Etapa | Fuente principal | Descripción | Campos clave exclusivos TC |
| :---- | :---- | :---- | :---- |
| **Tráfico** | BT_CCARD_APPROVAL_RATE_DENOMINATOR + BT_CRD_OM_APPLICATIONS | Evaluaciones de TC (solo MLB) | FLAG_OPF, prev_status |
| **Uso** | BT_CRD_OM_APPLICATIONS + BT_CCARD_ACCOUNT + BT_CCARD_PURCHASE | Aprobados TC con emisión y consumo | flag_full_micro, FLAG_OPF, tpv_primer_uso, tpv_primer_mes |
| **Encendidos Totales** | BT_CCARD_PROPOSAL | Propuestas TC activas | flag_full_micro, tipo_oferta, FLAG_OPF |
| **Originaciones** | BT_CCARD_PURCHASE | Compras con tarjeta de crédito | FLAG_OPF, transacciones, tpv_total, ticket_promedio |
| **Encendidos MA** | BT_CRD_OM_APPLICATIONS + BT_CCARD_PROPOSAL | Aprobados TC Mar Abierto | flag_full_micro, FLAG_OPF, monto_limite, CRD_SCORE |
| **Congrats On-Hold** | BT_CRD_NAV_PATHFINDER | Congrats Open Finance TC | Solo presencia (CUS_CUST_ID, TIM_MONTH) |

### Open Finance (OPF)

```sql
-- Lógica de FLAG_OPF
CASE WHEN score_opf IS NULL THEN 0 ELSE 1 END AS FLAG_OPF
```

Solo aplica a **Credit Card (TC)**. En CC y CONGRATS_ONHOLD se setea como NULL.

---

## 5. Job ETL — BQ_DM_MP_OPEN_DATA_DASHBOARD

### Referencia de Step UUIDs (DataFlow)

> Para inspeccionar el código SQL de un step, usar get_step_code con el step_uuid correspondiente sobre el Job ID **374897**.

| # | Step | step_uuid | Producto | Conexión GCP |
| :---- | :---- | :---- | :---- | :---- |
| 1 | CC - TRACKS | step_6 | CC | 116967 |
| 2 | TC TRACKS | 8e2a424c-5a15-4ba5-a708-be17671bdb4f | TC | 116967 |
| 3 | CC - Tráfico | step_7 | CC | 116967 |
| 4 | TC - Tráfico | step_1 | TC | 116967 |
| 5 | CC - Uso | step_11 | CC | 116967 |
| 6 | TC - Uso | step_5 | TC | 116967 |
| 7 | CC - Encendidos Totales | step_9 | CC | 116967 |
| 8 | TC - Encendidos Totales | step_2 | TC | 116967 |
| 9 | CC - Originaciones y NCU Totales | step_8 | CC | 116967 |
| 10 | TC - Originaciones Totales | step_3 | TC | 116967 |
| 11 | CC - Encendidos MA | step_10 | CC | 116967 |
| 12 | TC - Encendidos MA | step_4 | TC | 116967 |
| 13 | JOIN CC | ETHyspr1vuMdSYBVTiEZ6 | CC | 116967 |
| 14 | JOIN TC | 0JzMVNDo1UOikKkumJiVB | TC | 116967 |
| 15 | GROUP | djNmBTpS1sftR5bRKSXCC | Ambos | 116967 |

---

## 6. Catálogo de Tablas

> ⚠️ **Acceso a las tablas:**
> - Las tablas TBL.* y STG.* residen en el proyecto SBOX `pdme000091-2wi4ujuj28p-furyid`, con acceso **restringido** al equipo DME_whcredits.
> - Para consumo general (Power BI, analistas, otros equipos), las tablas TBL se publicaron como **vistas en meli-bi-data.WHOWNER** con el mismo nombre.
> - **Para consultar:** usar `meli-bi-data.WHOWNER.DM_MP_CRD_OPEN_DATA_DASHBOARD`, `meli-bi-data.WHOWNER.DM_MP_CCARD_OPEN_DATA_DASHBOARD` y `meli-bi-data.WHOWNER.DM_MP_OPEN_DATA_GROUPED`.
> - Las tablas STG.* son intermedias y **no tienen vistas públicas**.

### 6.1 TBL.DM_MP_CRD_OPEN_DATA_DASHBOARD (ID: 87971)

| Propiedad | Valor |
| :---- | :---- |
| **Vista WHOWNER** | meli-bi-data.WHOWNER.DM_MP_CRD_OPEN_DATA_DASHBOARD |
| **Descripción** | Tabla consolidada de métricas CC para el tablero Open Data Dashboard |
| **Granularidad** | 1 fila = 1 usuario × 1 mes × 1 site |
| **Partición** | TIM_MONTH (MONTH) |
| **Clustering** | SIT_SITE_ID, CUS_CUST_ID |
| **Refresh** | Mensual (DELETE + INSERT del rango reprocesado) |

**Campos principales (60 columnas):**

| Campo | Tipo | Descripción |
| :---- | :---- | :---- |
| SIT_SITE_ID | STRING | Site ID (MLA, MLB, MLM) |
| CUS_CUST_ID | INTEGER | ID del usuario |
| TIM_MONTH | DATE | Mes de referencia |
| FLAG_CC_TRAFICO | INTEGER | 1 si el usuario aparece en tráfico CC |
| FLAG_CC_USO | INTEGER | 1 si el usuario aparece en uso CC |
| FLAG_CC_ENCENDIDOS_TOTALES | INTEGER | 1 si tiene propuesta CC |
| FLAG_CC_ORIGINACIONES_TOTALES | INTEGER | 1 si originó crédito CC |
| FLAG_CC_ENCENDIDOS_MA | INTEGER | 1 si aprobado en MA CC |
| FLAG_CC_CONGRATS_ONHOLD | INTEGER | 1 si llegó a congrats OH CC |
| CC_TRAFICO_STATUS | STRING | Estado de la aplicación |
| CC_TRAFICO_FLOW_RESOLUTION | STRING | Resolución del flujo |
| CC_TRAFICO_SOURCE_CHANNEL | STRING | Canal de origen |
| CC_TRAFICO_SOURCE_CLIENT | STRING | Cliente de origen |
| CC_TRAFICO_SOURCE_PLACEMENT | STRING | Placement de origen |
| CC_TRAFICO_MOTIVO | STRING | Motivo de rechazo |
| CC_TRAFICO_CHECK_LINEA | STRING | CON_LINEA / SIN_LINEA |
| CC_TRAFICO_RATING_CHAR | STRING | Rating crediticio |
| CC_TRAFICO_NISE_TAG | STRING | NISE tag |
| CC_TRAFICO_PREV_EVALUATION_ID | STRING | ID de evaluación previa |
| CC_TRAFICO_INTENTOS_RECHAZADOS | INTEGER | Intentos rechazados en el mes |
| CC_TRAFICO_INTENTOS_APROBADOS | INTEGER | Intentos aprobados en el mes |
| CC_USO_SOURCE_PLACEMENT | STRING | Placement de origen uso |
| CC_USO_FLOW_RESOLUTION | STRING | Resolución del flujo uso |
| CC_USO_SOURCE_CHANNEL | STRING | Canal de origen uso |
| CC_USO_SOURCE_CLIENT | STRING | Cliente de origen uso |
| CC_USO_FLAG_ADOPTION_30D | INTEGER | 1 si primer crédito dentro de 30 días |
| CC_USO_TPV_SEGMENT | STRING | Segmento de TPV del primer crédito |
| CC_USO_NISE_TAG | STRING | NISE tag uso |
| CC_USO_RATING_CHAR | STRING | Rating uso |
| CC_USO_MODALITY | STRING | Modalidad de propuesta |
| CC_USO_FECHA_PRIMERA_PROPUESTA | DATE | Fecha de la propuesta más antigua |
| CC_USO_FLAG_PROPUESTA_MAS_30D | INTEGER | 1 si > 30 días entre aprobación y propuesta |
| CC_USO_FECHA_PRIMER_CREDITO | DATE | Fecha del primer crédito |
| CC_USO_FLAG_CREDITO_MAS_30D | INTEGER | 1 si > 30 días entre aprobación y crédito |
| CC_USO_TPV_ORIGINADO | NUMERIC | TPV originado (moneda local) |
| CC_USO_TPV_ORIGINADO_USD | NUMERIC | TPV originado (USD) |
| CC_USO_LIMITE | NUMERIC | Límite otorgado (moneda local) |
| CC_USO_LIMITE_USD | NUMERIC | Límite otorgado (USD) |
| CC_USO_SEGMENTO_USO | STRING | Segmento uso CC: 'Uso dentro del primer mes' / 'Uso fuera del primer mes' / 'Sin uso' |
| CC_ENCENDIDOS_TOTALES_OFFER_TYPE | STRING | Tipo oferta encendidos (OPEN_MARKET / PRESCORED) |
| CC_ORIGINACIONES_FLAG_PRIMER_CREDITO | INTEGER | Flag primer crédito (FLAG_FST_CRED) |
| CC_ORIGINACIONES_TIPO_OFERTA | STRING | OPEN MARKET / PRESCORED |
| CC_ORIGINACIONES_ADOPTION_BUCKET | STRING | Bucket de adopción (OM_ADOP_30, etc.) |
| CC_ORIGINACIONES_CANTIDAD_CREDITOS | INTEGER | Cantidad de créditos |
| CC_ORIGINACIONES_TPV_TOTAL | NUMERIC | TPV originaciones (moneda local) |
| CC_ORIGINACIONES_TPV_TOTAL_USD | NUMERIC | TPV originaciones (USD) |
| CC_ENCENDIDOS_MA_MODALITY | STRING | Modalidad propuesta MA |
| CC_ENCENDIDOS_MA_RATING_CHAR | STRING | Rating encendidos MA |
| CC_ENCENDIDOS_MA_NISE_TAG | STRING | NISE tag encendidos MA |
| CC_ENCENDIDOS_MA_SOURCE_PLACEMENT | STRING | Placement encendidos MA |
| CC_ENCENDIDOS_MA_FLOW_RESOLUTION | STRING | Resolución flujo encendidos MA |
| CC_ENCENDIDOS_MA_SOURCE_CHANNEL | STRING | Canal encendidos MA |
| CC_ENCENDIDOS_MA_SOURCE_CLIENT | STRING | Cliente encendidos MA |
| CC_ENCENDIDOS_MA_CRD_MODEL | STRING | Modelo crediticio |
| CC_ENCENDIDOS_MA_CRD_VERSION | NUMERIC | Versión del modelo |
| CC_ENCENDIDOS_MA_MONTO_LINEA | NUMERIC | Monto línea (moneda local) |
| CC_ENCENDIDOS_MA_MONTO_LINEA_USD | NUMERIC | Monto línea (USD) |
| CC_ENCENDIDOS_MA_CRD_SCORE | BIGNUMERIC | Score crediticio |
| AUD_INS_DTTM | DATETIME | Fecha inserción |
| AUD_UPD_DTTM | DATETIME | Fecha actualización |

---

### 6.2 TBL.DM_MP_CCARD_OPEN_DATA_DASHBOARD (ID: 87970)

| Propiedad | Valor |
| :---- | :---- |
| **Vista WHOWNER** | meli-bi-data.WHOWNER.DM_MP_CCARD_OPEN_DATA_DASHBOARD |
| **Descripción** | Tabla consolidada de métricas TC para el tablero Open Data Dashboard |
| **Granularidad** | 1 fila = 1 usuario × 1 mes × 1 site |
| **Partición** | TIM_MONTH (MONTH) |
| **Clustering** | SIT_SITE_ID, CUS_CUST_ID |

**Campos principales (67 columnas):**

| Campo | Tipo | Descripción |
| :---- | :---- | :---- |
| SIT_SITE_ID | STRING | Site ID (MLB, MLM) |
| CUS_CUST_ID | INTEGER | ID del usuario |
| TIM_MONTH | DATE | Mes de referencia |
| FLAG_TC_TRAFICO | INTEGER | 1 si el usuario aparece en tráfico TC |
| FLAG_TC_USO | INTEGER | 1 si el usuario aparece en uso TC |
| FLAG_TC_ENCENDIDOS_TOTALES | INTEGER | 1 si tiene propuesta TC |
| FLAG_TC_ORIGINACIONES_TOTALES | INTEGER | 1 si originó compra con TC |
| FLAG_TC_ENCENDIDOS_MA | INTEGER | 1 si aprobado en MA TC |
| FLAG_TC_CONGRATS_ONHOLD | INTEGER | 1 si llegó a congrats OH TC |
| TC_TRAFICO_PREV_STATUS | STRING | Estado previo de la evaluación |
| TC_TRAFICO_STATUS | STRING | Estado de la aplicación |
| TC_TRAFICO_FLOW_RESOLUTION | STRING | Resolución del flujo |
| TC_TRAFICO_SOURCE_CHANNEL | STRING | Canal de origen |
| TC_TRAFICO_SOURCE_CLIENT | STRING | Cliente de origen |
| TC_TRAFICO_SOURCE_PLACEMENT | STRING | Placement de origen |
| TC_TRAFICO_MOTIVO | STRING | Motivo de rechazo |
| TC_TRAFICO_CHECK_LINEA | STRING | CON_LINEA / SIN_LINEA |
| TC_TRAFICO_RATING_CHAR | STRING | Rating crediticio |
| TC_TRAFICO_NISE_TAG | STRING | NISE tag |
| TC_TRAFICO_PREV_EVALUATION_ID | STRING | ID de evaluación previa |
| TC_TRAFICO_FLAG_OPF | INTEGER | Flag Open Finance tráfico |
| TC_USO_SOURCE_PLACEMENT | STRING | Placement de origen uso |
| TC_USO_FLOW_RESOLUTION | STRING | Resolución del flujo uso |
| TC_USO_SOURCE_CHANNEL | STRING | Canal de origen uso |
| TC_USO_SOURCE_CLIENT | STRING | Cliente de origen uso |
| TC_USO_NISE_TAG | STRING | NISE tag uso |
| TC_USO_RATING_CHAR | STRING | Rating uso |
| TC_USO_FLAG_FULL_MICRO | STRING | Full (límite > 100) / Micro (≤ 100) |
| TC_USO_FLAG_ADOPCION | INTEGER | 1 si emisión dentro de 30 días |
| TC_USO_FLAG_PRIMER_USO | INTEGER | 1 si primer consumo dentro de 30 días |
| TC_USO_PURCH_ORIGINATION_PLACEM | STRING | Placement del primer consumo |
| TC_USO_PURCH_OP_CARD_TYPE | STRING | Tipo de tarjeta del primer consumo |
| TC_USO_FECHA_PRIMERA_EMISION | DATE | Fecha de primera emisión |
| TC_USO_FLAG_EMISION_MAS_30D | INTEGER | 1 si emisión más de 30 días post-aprobación |
| TC_USO_FECHA_PRIMER_CONSUMO | DATE | Fecha del primer consumo |
| TC_USO_FLAG_CONSUMO_MAS_30D | INTEGER | 1 si consumo más de 30 días post-emisión |
| TC_USO_FLAG_OPF | INTEGER | Flag Open Finance uso |
| TC_USO_TPV_PRIMER_USO | NUMERIC | TPV del primer consumo (moneda local) |
| TC_USO_TPV_PRIMER_USO_USD | NUMERIC | TPV del primer consumo (USD) |
| TC_USO_TPV_PRIMER_MES | NUMERIC | TPV acumulado primeros 30 días (moneda local) |
| TC_USO_TPV_PRIMER_MES_USD | NUMERIC | TPV acumulado primeros 30 días (USD) |
| TC_USO_SEGMENTO_USO | STRING | Segmento de uso TC |
| TC_ENCENDIDOS_TOTALES_FLAG_FULL_MICRO | STRING | Full/Micro en encendidos |
| TC_ENCENDIDOS_TOTALES_TIPO_OFERTA | STRING | Tipo oferta en encendidos |
| TC_ENCENDIDOS_TOTALES_FLAG_OPF | INTEGER | Flag Open Finance encendidos |
| TC_ORIGINACIONES_TOTALES_TIPO_OFERTA | STRING | OPEN_MARKET / PRESCORED |
| TC_ORIGINACIONES_TOTALES_TRANSACCIONES | INTEGER | Cantidad de compras |
| TC_ORIGINACIONES_TOTALES_PRIMERA_TXN_MES | DATETIME | Primera compra del mes |
| TC_ORIGINACIONES_TOTALES_ULTIMA_TXN_MES | DATETIME | Última compra del mes |
| TC_ORIGINACIONES_TOTALES_FLAG_OPF | INTEGER | Flag Open Finance originaciones |
| TC_ORIGINACIONES_TOTALES_TPV_TOTAL | NUMERIC | TPV originaciones (moneda local) |
| TC_ORIGINACIONES_TOTALES_TPV_TOTAL_USD | NUMERIC | TPV originaciones (USD) |
| TC_ORIGINACIONES_TOTALES_TICKET_PROMEDIO | NUMERIC | Ticket promedio (moneda local) |
| TC_ORIGINACIONES_TOTALES_TICKET_PROMEDIO_USD | NUMERIC | Ticket promedio (USD) |
| TC_ENCENDIDOS_MA_RATING_CHAR | STRING | Rating encendidos MA |
| TC_ENCENDIDOS_MA_NISE_TAG | STRING | NISE tag encendidos MA |
| TC_ENCENDIDOS_MA_SOURCE_PLACEMENT | STRING | Placement encendidos MA |
| TC_ENCENDIDOS_MA_FLOW_RESOLUTION | STRING | Resolución flujo encendidos MA |
| TC_ENCENDIDOS_MA_SOURCE_CHANNEL | STRING | Canal encendidos MA |
| TC_ENCENDIDOS_MA_SOURCE_CLIENT | STRING | Cliente encendidos MA |
| TC_ENCENDIDOS_MA_FLAG_FULL_MICRO | STRING | Full/Micro encendidos MA |
| TC_ENCENDIDOS_MA_CRD_MODEL | STRING | Modelo crediticio |
| TC_ENCENDIDOS_MA_CRD_VERSION | NUMERIC | Versión del modelo |
| TC_ENCENDIDOS_MA_CRD_SCORE | NUMERIC | Score crediticio |
| TC_ENCENDIDOS_MA_FLAG_OPF | INTEGER | Flag Open Finance encendidos MA |
| TC_ENCENDIDOS_MA_MONTO_LIMITE | NUMERIC | Monto límite (moneda local) |
| TC_ENCENDIDOS_MA_MONTO_LIMITE_USD | NUMERIC | Monto límite (USD) |
| AUD_INS_DTTM | DATETIME | Fecha inserción |
| AUD_UPD_DTTM | DATETIME | Fecha actualización |

---

### 6.3 TBL.DM_MP_OPEN_DATA_GROUPED (ID: 93835) — TABLA PRINCIPAL PARA ANÁLISIS

| Propiedad | Valor |
| :---- | :---- |
| **Vista WHOWNER** | meli-bi-data.WHOWNER.DM_MP_OPEN_DATA_GROUPED |
| **Descripción** | Data Mart agrupado para consumo BI del Open Data Dashboard |
| **Granularidad** | 1 fila = 1 combinación de dimensiones |
| **Partición** | TIM_MONTH (DAY) |
| **Clustering** | TIM_MONTH, SIT_SITE_ID, TIPO_PRODUCTO, TIPO_QUERY |
| **Refresh** | Mensual (DELETE + INSERT) |

**Campos (35 columnas):**

| Campo | Tipo | Descripción |
| :---- | :---- | :---- |
| SIT_SITE_ID | STRING | Site ID |
| TIM_MONTH | DATE | Mes de referencia |
| TIPO_PRODUCTO | STRING | CONSUMER CREDITS / CREDIT CARD |
| TIPO_QUERY | STRING | TRAFICO, USO, ENCENDIDOS_TOTALES, ORIGINACIONES, ENCENDIDOS_MA, CONGRATS_ONHOLD |
| FLOW_RESOLUTION | STRING | Resolución del flujo |
| SOURCE_PLACEMENT | STRING | Placement de origen |
| SOURCE_CHANNEL | STRING | Canal de origen |
| SOURCE_CLIENT | STRING | Cliente de origen |
| STATUS | STRING | Estado (tráfico) |
| MOTIVO | STRING | Motivo (tráfico) |
| CHECK_LINEA | STRING | Check línea (tráfico) |
| RATING_CHAR | STRING | Rating crediticio |
| NISE_TAG | STRING | NISE tag |
| TIPO_OFERTA | STRING | Tipo de oferta |
| MODALITY | STRING | Modalidad |
| CRD_MODEL | STRING | Modelo crediticio |
| ADOPTION_BUCKET | STRING | Bucket adopción |
| FLAG_OPF | INTEGER | Flag Open Finance (solo TC) |
| FLAG_FULL_MICRO | STRING | Full/Micro (solo TC) |
| SEGMENTO_USO | STRING | Segmento de uso |
| ⭐ FLAG_FST_CRED | INTEGER | Flag primer crédito (solo CC ORIGINACIONES) |
| TOTAL_USERS | INTEGER | COUNT DISTINCT CUS_CUST_ID |
| TPV_TOTAL | NUMERIC | TPV total (moneda local) |
| TPV_TOTAL_USD | NUMERIC | TPV total (USD) |
| TPV_FIRST_USE | NUMERIC | TPV primer uso (moneda local) |
| TPV_FIRST_USE_USD | NUMERIC | TPV primer uso (USD) |
| TPV_FIRST_MONTH | NUMERIC | TPV primer mes (moneda local) |
| TPV_FIRST_MONTH_USD | NUMERIC | TPV primer mes (USD) |
| LIMIT_AMT | NUMERIC | Monto límite (moneda local) |
| LIMIT_AMT_USD | NUMERIC | Monto límite (USD) |
| TOTAL_TRX | INTEGER | Total transacciones |
| INTENTOS_RECHAZADOS | INTEGER | Intentos rechazados (solo CC TRAFICO) |
| INTENTOS_APROBADOS | INTEGER | Intentos aprobados (solo CC TRAFICO) |
| AUD_INS_DTTM | DATETIME | Fecha inserción |
| AUD_UPD_DTTM | DATETIME | Fecha actualización |

### Matriz de Dimensiones Pobladas por TIPO_QUERY

| Dimension | TRAFICO | USO | ENCENDIDOS_TOT | ORIGINACIONES | ENCENDIDOS_MA | CONGRATS_OH |
| :---- | :---- | :---- | :---- | :---- | :---- | :---- |
| FLOW_RESOLUTION | ✓ | ✓ | - | - | ✓ | - |
| SOURCE_PLACEMENT | ✓ | ✓ | - | - | ✓ | - |
| SOURCE_CHANNEL | ✓ | ✓ | - | - | ✓ | - |
| SOURCE_CLIENT | ✓ | ✓ | - | - | ✓ | - |
| STATUS | ✓ | - | - | - | - | - |
| MOTIVO | ✓ | - | - | - | - | - |
| CHECK_LINEA | ✓ | - | - | - | - | - |
| RATING_CHAR | ✓ | ✓ | - | - | ✓ | - |
| NISE_TAG | ✓ | ✓ | - | - | ✓ | - |
| TIPO_OFERTA | - | - | ✓ | ✓ | - | - |
| MODALITY | - | CC | - | - | CC | - |
| CRD_MODEL | - | - | - | - | ✓ | - |
| ADOPTION_BUCKET | - | - | - | CC | - | - |
| FLAG_OPF | TC | TC | TC | TC | TC | - |
| FLAG_FULL_MICRO | - | TC | TC | - | TC | - |
| SEGMENTO_USO | - | ✓ | - | - | - | - |
| FLAG_FST_CRED | - | - | - | CC | - | - |

**Leyenda:** ✓ = ambos productos, CC = solo Consumer Credits, TC = solo Credit Card, - = NULL

### Métricas Pobladas por TIPO_QUERY

| Metrica | TRAFICO | USO | ENCENDIDOS_TOT | ORIGINACIONES | ENCENDIDOS_MA | CONGRATS_OH |
| :---- | :---- | :---- | :---- | :---- | :---- | :---- |
| TOTAL_USERS | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| TPV_TOTAL | 0 | CC | 0 | ✓ | 0 | 0 |
| TPV_FIRST_USE | 0 | TC | 0 | 0 | 0 | 0 |
| TPV_FIRST_MONTH | 0 | TC | 0 | 0 | 0 | 0 |
| LIMIT_AMT | 0 | 0 | CC | 0 | ✓ | 0 |
| TOTAL_TRX | 0 | 0 | 0 | ✓ | 0 | 0 |
| INTENTOS_RECHAZADOS | CC | 0 | 0 | 0 | 0 | 0 |
| INTENTOS_APROBADOS | CC | 0 | 0 | 0 | 0 | 0 |

---

### 6.4 Catálogo de Tablas Fuente (WHOWNER)

| Tabla | Steps que la usan | Campos clave consumidos |
| :---- | :---- | :---- |
| BT_CRD_NAV_PATHFINDER | CC-TRACKS, TC-TRACKS | CUS_CUST_ID, SIT_SITE_ID, CRD_NAV_DS_DATE, CRD_NAV_PATH, CRD_NAV_EVENT_DATA |
| BT_CRD_OM_APPLICATIONS | CC-Trafico, CC-Uso, CC-Encendidos Tot., CC-Encendidos MA, TC-Trafico, TC-Uso, TC-Encendidos Tot., TC-Originaciones, TC-Encendidos MA | CUS_CUST_ID_BORROWER, SIT_SITE_ID, STATUS, FLOW_RESOLUTION, SOURCE_*, PREV_EVALUATION_ID, flow_id |
| BT_MP_CREDITS_PROPOSAL_DETAIL | CC-Encendidos Tot. | CUS_CUST_ID_BORROWER, SIT_SITE_ID, CRD_OFFER_TYPE, CRD_PROP_STATUS_ID, TIM_DAY |
| BT_MP_CREDITS_PROPOSAL_HIST | CC-Uso, CC-Originaciones | CUS_CUST_ID_BORROWER, CRD_PROP_MODALITY_ID, CRD_PROP_AMOUNT, CRD_PROP_LAST_UPDATE_ID |
| BT_MP_CREDITS_CREDIT_DETAIL | CC-Uso, CC-Originaciones | CUS_CUST_ID_BORROWER, CRD_CREDIT_ID, CRD_CREDIT_AMOUNT, FLAG_FST_CRED, CRD_CREDIT_TYPE, CRD_CREDIT_STATUS_ID |
| BT_CRD_CREDITS_RISK_SCORING | CC-Trafico | CUS_CUST_ID, CRD_SCORE, CRD_MODEL, CRD_VERSION, VALID_FROM_DT, VALID_TO_DT |
| BT_VU_MODEL_RATING | CC-Trafico, CC-Uso, CC-Encendidos MA | CUS_CUST_ID, SIT_SITE_ID, INTERNAL_RATING_TAG, VALID_FROM_DT, VALID_TO_DT, CRD_MODEL |
| BT_VU_ASSUMED_INCOME | CC-Trafico, CC-Uso, CC-Encendidos MA, TC-Trafico, TC-Encendidos MA | CUS_CUST_ID, NISE_TAG, VALID_FROM_DT, VALID_TO_DT |
| LK_CURRENCY_CONVERTION | JOIN CC, JOIN TC | TIM_DAY, SIT_SITE_ID, USD_RATIO |
| BT_CCARD_APPROVAL_RATE_DENOMINATOR | TC-Trafico | CUS_CUST_ID, TIM_MONTH, CCARD_FLAG_RATING_CHAR, PREV_PLACEMENT, CCARD_MOTIVO_RECHAZO, CCARD_FLAG_OPEN_FINANCE — Solo MLB |
| BT_CCARD_PROPOSAL | TC-Encendidos Tot., TC-Encendidos MA | CUS_CUST_ID, CCARD_PROPOSAL_DT, CCARD_GLOBAL_LIMIT_AMT_LC |
| BT_CCARD_PURCHASE | TC-Uso, TC-Originaciones | CUS_CUST_ID, CCARD_PURCH_CREATED_DT, CCARD_PURCH_AMT_LC, CCARD_PURCH_ORIGINATION_PLACEM |
| BT_CCARD_ACCOUNT | TC-Uso | CUS_CUST_ID, CCARD_ISSUE_DT |

---

## 7. Diccionario de Métricas

| Métrica | Descripción | CC | TC |
| :---- | :---- | :---- | :---- |
| **TOTAL_USERS** | COUNT DISTINCT CUS_CUST_ID | ✓ | ✓ |
| **TPV_TOTAL** | Volumen total originado/transaccionado (moneda local) | ✓ | ✓ |
| **TPV_TOTAL_USD** | TPV convertido a USD | ✓ | ✓ |
| **TPV_FIRST_USE** | TPV del primer uso/consumo (solo TC) | ✗ | ✓ |
| **TPV_FIRST_MONTH** | TPV del primer mes post-aprobación (solo TC) | ✗ | ✓ |
| **LIMIT_AMT** | Monto límite otorgado | ✓ | ✓ |
| **TOTAL_TRX** | Total de transacciones/créditos | ✓ | ✓ |
| **INTENTOS_RECHAZADOS** | Cantidad de intentos rechazados (solo CC TRAFICO) | ✓ | ✗ |
| **INTENTOS_APROBADOS** | Cantidad de intentos aprobados (solo CC TRAFICO) | ✓ | ✗ |

---

## 8. Glosario de Conceptos

| Término | Definición |
| :---- | :---- |
| **Consumer Credits (CC)** | Créditos personales de consumo otorgados por MercadoPago |
| **Credit Card (TC)** | Tarjeta de crédito MercadoPago |
| **Mar Abierto (MA)** | Canal de originación donde el usuario solicita activamente un crédito |
| **Prescored** | Usuarios a los que se les ofrece crédito proactivamente |
| **Open Market** | Usuarios que llegan al funnel por demanda propia (no prescored) |
| **Encendidos** | Propuestas activas de crédito (ofertas disponibles para el usuario) |
| **Originaciones** | Créditos efectivamente desembolsados o compras realizadas con TC |
| **FLAG_FST_CRED** | Flag de primer crédito del usuario (1) o recurrente (0) |
| **NISE_TAG** | Tag de Nivel Socioeconómico Estimado del usuario |
| **RATING_CHAR** | Rating crediticio interno basado en modelos de scoring |
| **FLAG_OPF** | Flag de Open Finance — scoring consumers_character_tc_opf (solo TC) |
| **Full/Micro** | Segmentación de TC: Full (> 100 moneda local) / Micro (≤ 100) |
| **Adoption Bucket** | Clasificación temporal entre propuesta y originación del primer crédito CC |
| **check_linea** | Si el usuario tiene línea de crédito activa: CON_LINEA / SIN_LINEA |
| **Congrats On-Hold** | Pantalla final del flujo de Open Finance donde el usuario recibe confirmación |
| **TPV** | Total Payment Volume — Volumen total procesado en moneda |
| **FLOW_RESOLUTION** | Resultado del flujo de aplicación (aprobado, rechazado, etc.) |
| **SOURCE_PLACEMENT** | Ubicación dentro del producto desde donde se originó la solicitud |
| **SOURCE_CHANNEL** | Canal de entrada del usuario al flujo (web, app, etc.) |
| **SOURCE_CLIENT** | Aplicación cliente que generó la solicitud |
| **USD_RATIO** | Tasa de conversión a USD desde LK_CURRENCY_CONVERTION al último día del mes |

---

## 9. Fórmulas de Cálculo

### Conversión a USD

```sql
campo_usd = campo_moneda_local * CUR.USD_RATIO

-- Donde CUR proviene de:
LEFT JOIN meli-bi-data.WHOWNER.LK_CURRENCY_CONVERTION CUR
  ON LAST_DAY(u.TIM_MONTH) = CUR.TIM_DAY
  AND u.SIT_SITE_ID = CUR.SIT_SITE_ID
```

### Segmento de Uso

```sql
-- CC
CASE
  WHEN CC_USO_FLAG_ADOPTION_30D    = 1 THEN 'Uso dentro del primer mes'
  WHEN CC_USO_FLAG_CREDITO_MAS_30D = 1 THEN 'Uso fuera del primer mes'
  ELSE                                       'Sin uso'
END AS segmento_uso

-- TC
CASE
  WHEN TC_USO_FLAG_PRIMER_USO      = 1 THEN 'Uso dentro del primer mes'
  WHEN TC_USO_FLAG_CONSUMO_MAS_30D = 1 THEN 'Uso fuera del primer mes'
  ELSE                                       'Sin uso'
END AS segmento_uso
```

### Check Línea (CC Tráfico)

```sql
CASE
  WHEN motivo LIKE '%ACTIVE_CREDIT_NOT_OK%'
    OR motivo LIKE '%APPROVED%'
    OR motivo LIKE '%PAUSED%'
    OR motivo LIKE '%PENDING%'
    OR motivo LIKE '%CANCELLED%'
    OR motivo LIKE '%ASSOCIATED_USER_HAS_LINE%'
  THEN 'CON_LINEA'
  ELSE 'SIN_LINEA'
END AS check_linea
```

### Adoption Bucket (CC Originaciones)

```sql
CASE
  WHEN CRD_OFFER_TYPE = 'OPEN MARKET' AND DATE_DIFF(credito, propuesta, DAY) <= 30  THEN 'OM_ADOP_30'
  WHEN CRD_OFFER_TYPE = 'OPEN MARKET' AND DATE_DIFF(credito, propuesta, DAY) <= 60  THEN 'OM_ADOP_60'
  WHEN CRD_OFFER_TYPE = 'OPEN MARKET' AND DATE_DIFF(credito, propuesta, DAY) <= 90  THEN 'OM_ADOP_90'
  WHEN CRD_OFFER_TYPE = 'OPEN MARKET' AND DATE_DIFF(credito, propuesta, DAY) <= 120 THEN 'OM_ADOP_120'
  WHEN CRD_OFFER_TYPE = 'OPEN MARKET' AND DATE_DIFF(credito, propuesta, DAY) > 120  THEN 'OM_ADOP_+120'
  WHEN CRD_OFFER_TYPE = 'PRESCORED'   AND DATE_DIFF(credito, propuesta, DAY) <= 30  THEN 'PS_ADOP_30'
  ELSE 'N/A'
END AS ADOPTION_BUCKET
```

### Rango de Fechas (todos los steps)

```sql
-- Ejemplo: si DATE_FROM = '2026-03-01' → DATE_FROM = '2026-02-01', DATE_TO = '2026-02-28'
SET DATE_FROM = DATE_SUB(DATE_TRUNC(DATE(<DATE_FROM>), MONTH), INTERVAL 1 MONTH);
SET DATE_TO   = DATE_SUB(DATE_TRUNC(DATE(<DATE_TO>), MONTH), INTERVAL 1 DAY);
```

---

## 10. Pendientes y Roadmap

### Cambios Recientes Desplegados (2026-03-05)

| Item | Descripción |
| :---- | :---- |
| ✅ FLAG_FST_CRED en GROUP | Propagado desde CC Originaciones → JOIN CC → GROUP. Incluido como dimensión 21 en los 12 bloques UNION ALL. |
| ✅ CC_USO_SEGMENTO_USO en TBL CC | Columna agregada a DM_MP_CRD_OPEN_DATA_DASHBOARD. |
| ✅ TIPO_OFERTA TC Originaciones corregido | Etiquetas invertidas corregidas: usuario con app OM aprobada = OPEN_MARKET. |

### Roadmap Futuro

| Item | Dependencia | Descripción |
| :---- | :---- | :---- |
| Dashboard Power BI | Tablas TBL publicadas | Desarrollo a cargo de **ycostilla** |
| Tráfico TC para MLM | **tomsanchez** | Extender BT_CCARD_APPROVAL_RATE_DENOMINATOR a MLM |
| Incorporar MLA completo | Decisión de negocio | MLA ya parcialmente integrado en CC |
| FLAG_OPF para CC | Evaluación | Actualmente solo aplica a TC |
| Incorporar FLAG_NCU | N/A | New Credit User en Originaciones |

---

## 11. Guía Operativa

### Ejecución Manual y Reproceso

```
-- Ejecución normal (reprocesa el mes anterior al parámetro):
execute_job(env="prod", jobId=374897, roleId=2493)

-- Reproceso de un mes específico (ej. enero 2026):
execute_job(env="prod", jobId=374897, roleId=2493,
  execution_parameters={"DF_TIME_FROM": "2026-02-01 00:00:00", "DF_TIME_TO": "2026-02-01 00:00:00"})
```

El job es **idempotente**: ejecutar múltiples veces con los mismos parámetros produce el mismo resultado.

### Validación Post-Ejecución

```sql
-- 1. Verificar que se insertaron datos para el mes esperado
SELECT TIM_MONTH, COUNT(1) AS rows, COUNT(DISTINCT CUS_CUST_ID) AS users
FROM `meli-bi-data.WHOWNER.DM_MP_OPEN_DATA_GROUPED`
WHERE TIM_MONTH = DATE_TRUNC(DATE_SUB(CURRENT_DATE(), INTERVAL 1 MONTH), MONTH)
GROUP BY 1;

-- 2. Verificar cobertura por producto y tipo_query
SELECT TIPO_PRODUCTO, TIPO_QUERY, SIT_SITE_ID,
  SUM(TOTAL_USERS) AS total_users
FROM `meli-bi-data.WHOWNER.DM_MP_OPEN_DATA_GROUPED`
WHERE TIM_MONTH = DATE_TRUNC(DATE_SUB(CURRENT_DATE(), INTERVAL 1 MONTH), MONTH)
GROUP BY 1, 2, 3
ORDER BY 1, 2, 3;
```

---

## 12. Queries de Ejemplo para Consumo

### Funnel Completo por Producto y País

```sql
SELECT
  TIPO_PRODUCTO,
  SIT_SITE_ID,
  TIM_MONTH,
  TIPO_QUERY,
  SUM(TOTAL_USERS) AS total_users
FROM `meli-bi-data.WHOWNER.DM_MP_OPEN_DATA_GROUPED`
WHERE TIM_MONTH >= '2025-01-01'
GROUP BY 1, 2, 3, 4
ORDER BY 1, 2, 3,
  CASE TIPO_QUERY
    WHEN 'TRAFICO' THEN 1
    WHEN 'ENCENDIDOS_TOTALES' THEN 2
    WHEN 'ENCENDIDOS_MA' THEN 3
    WHEN 'ORIGINACIONES' THEN 4
    WHEN 'USO' THEN 5
    WHEN 'CONGRATS_ONHOLD' THEN 6
  END;
```

### Tasa de Aprobación CC (corrigiendo denominador)

```sql
SELECT
  TIM_MONTH,
  SIT_SITE_ID,
  SUM(INTENTOS_APROBADOS) AS aprobados,
  SUM(INTENTOS_RECHAZADOS) AS rechazados,
  SAFE_DIVIDE(SUM(INTENTOS_APROBADOS),
    SUM(INTENTOS_APROBADOS) + SUM(INTENTOS_RECHAZADOS)) AS approval_rate
FROM `meli-bi-data.WHOWNER.DM_MP_OPEN_DATA_GROUPED`
WHERE TIPO_PRODUCTO = 'CONSUMER CREDITS'
  AND TIPO_QUERY = 'TRAFICO'
GROUP BY 1, 2
ORDER BY 1, 2;
```

### Originaciones por Tipo de Oferta y Primer Crédito

```sql
SELECT
  TIM_MONTH,
  SIT_SITE_ID,
  TIPO_OFERTA,
  FLAG_FST_CRED,
  SUM(TOTAL_USERS) AS users,
  SUM(TPV_TOTAL_USD) AS tpv_usd,
  SUM(TOTAL_TRX) AS creditos
FROM `meli-bi-data.WHOWNER.DM_MP_OPEN_DATA_GROUPED`
WHERE TIPO_PRODUCTO = 'CONSUMER CREDITS'
  AND TIPO_QUERY = 'ORIGINACIONES'
GROUP BY 1, 2, 3, 4
ORDER BY 1, 2, 3, 4;
```

### Segmento de Uso por Producto

```sql
SELECT
  TIM_MONTH,
  TIPO_PRODUCTO,
  SEGMENTO_USO,
  SUM(TOTAL_USERS) AS users
FROM `meli-bi-data.WHOWNER.DM_MP_OPEN_DATA_GROUPED`
WHERE TIPO_QUERY = 'USO'
  AND SEGMENTO_USO IS NOT NULL
GROUP BY 1, 2, 3
ORDER BY 1, 2, 3;
```

### Open Finance (OPF) en TC

```sql
SELECT
  TIM_MONTH,
  TIPO_QUERY,
  FLAG_OPF,
  SUM(TOTAL_USERS) AS users
FROM `meli-bi-data.WHOWNER.DM_MP_OPEN_DATA_GROUPED`
WHERE TIPO_PRODUCTO = 'CREDIT CARD'
  AND FLAG_OPF IS NOT NULL
GROUP BY 1, 2, 3
ORDER BY 1, 2, 3;
```

---

## 13. FAQ y Gotchas

### Preguntas Frecuentes

**P: ¿Por qué TOTAL_USERS = 0 para CREDIT CARD / TRAFICO en MLM?**
R: El step TC-Tráfico solo genera datos para MLB (BT_CCARD_APPROVAL_RATE_DENOMINATOR no tiene columna de site, se asume MLB). Comportamiento esperado.

**P: ¿Cuál es la diferencia entre CC_USO_TPV_ORIGINADO y CC_ORIGINACIONES_TPV_TOTAL?**
| Campo | Etapa | Qué mide |
| :---- | :---- | :---- |
| CC_USO_TPV_ORIGINADO | USO | Monto del **primer crédito** del usuario (solo 1, el más antiguo) |
| CC_ORIGINACIONES_TPV_TOTAL | ORIGINACIONES | Monto **total** de todos los créditos originados en el mes |

**P: ¿Por qué hay usuarios con FLAG_CC_ORIGINACIONES_TOTALES = 1 pero FLAG_CC_TRAFICO = 0?**
R: Porque las originaciones incluyen créditos **prescored** que no pasan por el flujo de tráfico de Mar Abierto.

**P: FLAG_OPF siempre es NULL en Consumer Credits?**
R: Correcto. FLAG_OPF solo aplica a Credit Card (TC).

### Gotchas

| Gotcha | Detalle |
| :---- | :---- |
| Filtrar GROUP sin considerar NULLs | Muchas dimensiones son NULL para ciertos TIPO_QUERY. Consultar la Matriz de Dimensiones. |
| Sumar TOTAL_USERS entre TIPO_QUERY | No hacerlo: un mismo usuario puede aparecer en TRAFICO y en ORIGINACIONES. |
| Comparar TPV_TOTAL entre CC y TC | En CC/USO = monto del primer crédito. En TC/USO no hay TPV_TOTAL; el equivalente es TPV_FIRST_USE. |
| Asumir que GROUP tiene nivel CUS_CUST_ID | La tabla GROUP es **agregada por dimensiones**. Para análisis por usuario, usar las tablas CC o TC. |
| INTENTOS_RECHAZADOS solo en CC TRAFICO | Para TC, estos campos son siempre 0. |
| MLA en CC vs TC | MLA en métricas CC sí, en TC no (ninguna métrica). |
| Mes de referencia | El job se ejecuta el día 1 y reprocesa el **mes anterior completo**. |

---

## 14. Reglas de Calidad de Datos

### Unicidad (Primary Key implícita)

| Tabla | Clave única esperada |
| :---- | :---- |
| DM_MP_CRD_OPEN_DATA_DASHBOARD | CUS_CUST_ID + SIT_SITE_ID + TIM_MONTH |
| DM_MP_CCARD_OPEN_DATA_DASHBOARD | CUS_CUST_ID + SIT_SITE_ID + TIM_MONTH |
| DM_MP_OPEN_DATA_GROUPED | Las 21 dimensiones del GROUP BY |

### Valores Permitidos (Enums)

| Campo | Valores válidos |
| :---- | :---- |
| SIT_SITE_ID (CC) | MLA, MLB, MLM |
| SIT_SITE_ID (TC) | MLB, MLM |
| TIPO_PRODUCTO | CONSUMER CREDITS, CREDIT CARD |
| TIPO_QUERY | TRAFICO, USO, ENCENDIDOS_TOTALES, ORIGINACIONES, ENCENDIDOS_MA, CONGRATS_ONHOLD |
| CC_TRAFICO_CHECK_LINEA | CON_LINEA, SIN_LINEA |
| CC_ORIGINACIONES_TIPO_OFERTA | OPEN MARKET, PRESCORED |
| TC_ORIGINACIONES_TOTALES_TIPO_OFERTA | OPEN_MARKET, PRESCORED |
| CC_USO_SEGMENTO_USO / TC_USO_SEGMENTO_USO | Uso dentro del primer mes, Uso fuera del primer mes, Sin uso |
| ADOPTION_BUCKET | OM_ADOP_30, OM_ADOP_60, OM_ADOP_90, OM_ADOP_120, OM_ADOP_+120, PS_ADOP_30, N/A |
| FLAG_OPF (TC) | 0, 1 |
| FLAG_FULL_MICRO (TC) | Full, Micro |
| FLAG_FST_CRED (CC ORIG) | 0, 1 |

---

## 16. Segmentación CHA vs Z — Metodología General (Consumer Credits)

> Documentado 2026-04-22. CHA/Z es una segmentación de scoring crediticio aplicable a **cualquier análisis** Consumer Credits (BNPL, PL, retención, adopción, etc.). **NO es específica de BNPL.**
> TC (Credit Card): campo equivalente pendiente de validación — no usar esta metodología para TC sin verificar.

### Definición de segmentos

| Segmento | Valor de RATING_CHAR | Descripción |
| :---- | :---- | :---- |
| **Z (SD)** | `'SD'` | Sin Datos — usuario sin scoring crediticio previo. Financieramente nuevo para el sistema. |
| **CHA** | `'E','F','G','H','I','J'` | Con rating interno. E-G = Premium, H = Mid, I-J = Risk. |
| **Sin clasificar** | NULL o ausente | No pasó por funnel OD (típicamente Prescored). Sin registro en la tabla. |

- **Tabla:** `meli-bi-data.WHOWNER.DM_MP_CRD_OPEN_DATA_DASHBOARD` (user-level, 1 fila por usuario × mes × site)
- **Campo primario:** `CC_ENCENDIDOS_MA_RATING_CHAR` · **Fallback:** `CC_TRAFICO_RATING_CHAR`
- **Gotcha:** RATING_CHAR **no existe** en `TIPO_QUERY = 'ORIGINACIONES'` de la tabla GROUP. Solo en TRAFICO, USO y ENCENDIDOS_MA. Siempre usar la tabla user-level para clasificar.

### CTE reutilizable (independiente de producto)

```sql
WITH ratings AS (
  SELECT
    CUS_CUST_ID, SIT_SITE_ID,
    COALESCE(CC_ENCENDIDOS_MA_RATING_CHAR, CC_TRAFICO_RATING_CHAR) AS rating_char,
    ROW_NUMBER() OVER (PARTITION BY CUS_CUST_ID, SIT_SITE_ID ORDER BY TIM_MONTH DESC) AS rn
  FROM `meli-bi-data.WHOWNER.DM_MP_CRD_OPEN_DATA_DASHBOARD`
  WHERE SIT_SITE_ID = '<MLB|MLM|MLA>'
    AND TIM_MONTH BETWEEN '<lookback_start>' AND '<date_to>'
    AND COALESCE(CC_ENCENDIDOS_MA_RATING_CHAR, CC_TRAFICO_RATING_CHAR) IS NOT NULL
),
latest_ratings AS (
  SELECT CUS_CUST_ID, SIT_SITE_ID,
    CASE
      WHEN rating_char = 'SD'                       THEN 'Z'
      WHEN rating_char IN ('E','F','G','H','I','J') THEN 'CHA'
      ELSE 'Sin clasificar'
    END AS segmento
  FROM ratings WHERE rn = 1
)
-- JOIN con cualquier tabla de hechos via CUS_CUST_ID + SIT_SITE_ID
```

---

## 17. CRD_PRODUCT_ID Consumer Credits por Site + Query BNPL (confirmado por AVA 2026-04-22)

### CRD_PRODUCT_ID para Consumer Credits MLM (confirmado por AVA 2026-04-22)

| Producto | CRD_PRODUCT_ID | Incluir en BNPL |
| :---- | :---- | :---- |
| BNPL principal | `CON_MLM_1` | ✅ |
| BNPL Open Market | `MA_CON_MLM` | ✅ |
| Micro BNPL | `MICRO_CON_MLM` | ✅ |
| Micro BNPL Open Market | `MICRO_MA_CON_MLM` | ✅ |
| Personal Loan (PL) | `PER_CON_MLM_1` | ❌ excluir |
| Dinero Extra (DE) | `CON_MLM_DE` | ❌ excluir |

> ⚠️ Hay registros legacy en minúsculas (pre-ago-2024). Usar `UPPER(CRD_PRODUCT_ID)` por seguridad.

### Equivalencia MLB ↔ MLM

| Concepto | MLB | MLM |
| :---- | :---- | :---- |
| PL | `PER_CON_MLB_1` | `PER_CON_MLM_1` |
| DE | `CON_MLB_DE` | `CON_MLM_DE` |
| BNPL principal | `CON_MLB_1` | `CON_MLM_1` |
| BNPL marketplace | `MA_CON_MLB` | `MA_CON_MLM` |

> ⚠️ Registros legacy en minúsculas (pre-ago-2024). Usar `UPPER(CRD_PRODUCT_ID)` siempre.

### Query BNPL originaciones por CHA/Z — MLM (usa CTE de Sección 16)



```sql
-- BNPL originaciones MLM clasificadas por CHA vs Z
-- Fuentes: BT_MP_CREDITS_CREDIT_DETAIL + DM_MP_CRD_OPEN_DATA_DASHBOARD
WITH ratings AS (
  SELECT
    CUS_CUST_ID,
    SIT_SITE_ID,
    COALESCE(CC_ENCENDIDOS_MA_RATING_CHAR, CC_TRAFICO_RATING_CHAR) AS rating_char,
    ROW_NUMBER() OVER (
      PARTITION BY CUS_CUST_ID, SIT_SITE_ID
      ORDER BY TIM_MONTH DESC
    ) AS rn
  FROM `meli-bi-data.WHOWNER.DM_MP_CRD_OPEN_DATA_DASHBOARD`
  WHERE SIT_SITE_ID = 'MLM'                        -- cambiar por 'MLB' si aplica
    AND TIM_MONTH BETWEEN '<lookback_start>' AND '<date_to>'
    AND COALESCE(CC_ENCENDIDOS_MA_RATING_CHAR, CC_TRAFICO_RATING_CHAR) IS NOT NULL
),
latest_ratings AS (
  SELECT CUS_CUST_ID, SIT_SITE_ID, rating_char
  FROM ratings WHERE rn = 1
)
SELECT
  DATE_TRUNC(CAST(d.CRD_CREDIT_CREATION_DT_ID AS DATE), MONTH) AS mes,
  CASE
    WHEN r.rating_char = 'SD'                        THEN 'Z'
    WHEN r.rating_char IN ('E','F','G','H','I','J')  THEN 'CHA'
    ELSE 'Sin clasificar'                             -- Prescored sin historial OD
  END AS segmento,
  COUNT(DISTINCT d.CUS_CUST_ID_BORROWER) AS originadores,
  COUNT(1)                                AS creditos,
  SUM(d.CRD_CREDIT_AMOUNT)               AS tpv_moneda_local
FROM `meli-bi-data.WHOWNER.BT_MP_CREDITS_CREDIT_DETAIL` d
LEFT JOIN latest_ratings r
  ON d.CUS_CUST_ID_BORROWER = r.CUS_CUST_ID
  AND d.SIT_SITE_ID          = r.SIT_SITE_ID
WHERE d.SIT_SITE_ID = 'MLM'
  AND UPPER(d.CRD_PRODUCT_ID) IN ('CON_MLM_1','MA_CON_MLM','MICRO_CON_MLM','MICRO_MA_CON_MLM')
  AND d.CRD_CREDIT_STATUS_ID NOT IN ('CANCELLED','ANNULLED')
  AND d.CRD_CREDIT_CREATION_DT_ID BETWEEN '<date_from>' AND '<date_to>'
GROUP BY 1, 2
ORDER BY 1, 2
```

### Hallazgos de referencia (MLM, Oct-25 a Mar-26)

| Mes | CHA (orig.) | Z (orig.) | Z share OD-clas. |
| :---- | :---- | :---- | :---- |
| Oct-25 | 96K | 549K | 85% |
| Nov-25 | 114K | 666K | 85% |
| Dic-25 | 115K | 662K | 85% |
| Ene-26 | 114K | 656K | 85% |
| Feb-26 | 121K | 685K | 85% |
| Mar-26 | 140K | 775K | 85% |

- Z = ~85% del universo OD-clasificado (CHA+Z), estable durante los 6 meses.
- Ticket promedio por crédito: Z ~$391 MXN · CHA ~$413 MXN (brecha < 6%).
- "Sin clasificar" representa ~73% del total de originaciones (canal Prescored, fuera de OD).
- Dashboard: [BNPL CHA vs Z MLM](https://grid.adminml.com/d/01KPVCDC4NBWTTYM53Y4849FC6/view) · `od-value-analysis/bnpl-cha-vs-z-mlm.html`

---

## 15. Changelog

| Versión | Fecha | Autor | Cambio |
| :---- | :---- | :---- | :---- |
| 1.0.0 | 2026-01-13 | angzambrano | Creación inicial del job con 15 steps |
| 1.1.0 | 2026-03-04 | angzambrano | Propagación de FLAG_FST_CRED hasta GROUP |
| 1.1.1 | 2026-03-04 | angzambrano | Activación de CC_USO_SEGMENTO_USO en JOIN CC |
| 1.1.2 | 2026-03-04 | angzambrano | Corrección de etiquetas TIPO_OFERTA invertidas en TC Originaciones |
| DOC 2.2 | 2026-03-05 | angzambrano | Documentación técnica completa (17 secciones) |
