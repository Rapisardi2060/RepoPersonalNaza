---
alwaysApply: true
priority: critical
type: custom-rule
---
# MercadoLibre MCP Authority-First Development Rule

This rule enforces mandatory consultation of three configured MCP servers before providing any implementation guidance. These MCPs serve as single sources of truth for Fury platform services, API specifications, and code quality.

**Pre-configured MCPs (from default-mcps.json):**
- `backend` — MCP namespace grouping Fury platform services (fury_for_development, kvs, os, secrets, bigqueue)
- `genai_code_review` — Automated code review and analysis
- `meli_appsec_codeguard` — Application security and code quality scanning

---

## 🚨 CRITICAL: MANDATORY MCP CONSULTATION

### NEVER provide guidance without MCP consultation for:
1. **Fury Services** → Must use `mcp__fury__search_sdk_docs`
2. **API Documentation** → Must use `mcp__fury__search_api_docs`
3. **MCP Discovery** → Must use `mcp__fury__find_mcp_server`
4. **Code Reviews** → Must use `mcp__genai_code_review__code_review_instructions` or `pr_review_search`
5. **Security Scanning** → Must use `mcp__meli_appsec_codeguard__*` tools
---

## 🎯 BACKEND NAMESPACE (MCP Gateway)

The `backend` namespace is a **proxy grouper** that provides unified access to multiple Fury-related MCPs:
- **fury_for_development** — Fury platform documentation and MCP discovery
- **kvs** — Key-Value Store service
- **os** — Object Storage service
- **bigqueue** — Big queue service
- **secrets** — Secrets service


### Tool 1: `search_sdk_docs` - SDK Documentation (from fury_for_development)
**MANDATORY for any Fury service implementation:**

**Trigger Keywords:**
- kvs, key-value store, bigqueue, message queue, mq
- object storage, os, document search, ds
- streaming, stream, workqueue, locks, sequence
- core library, fury sdk, client setup, batch operations

**Required Parameters:**
- `service`: kvs | bigqueue | os | ds | stream | workqueue | locks | sequence | core
- `language`: java | go | python | typescript
- `query`: specific implementation question

**Usage Pattern:**
```
User asks about KVS →
MUST call mcp__fury__search_sdk_docs(service="kvs", language="java", query="client setup") →
Base ALL responses on returned documentation
```

### Tool 2: `search_api_docs` - API Documentation (from fury_for_development)
**MANDATORY for any Fury application API:**

**Trigger Keywords:**
- api documentation, current api, existing api, this api
- fury application, api architecture, endpoints
- authentication, api configuration

**Required Parameters:**
- `api_name_to_search`: exact application name
- `query`: optional specific question

**Usage Pattern:**
```
User asks about Items API →
MUST call mcp__fury__search_api_docs(api_name_to_search="items", query="endpoints") →
Provide documentation exactly as returned
```

### Tool 3: `find_mcp_server` - MCP Discovery (from fury_for_development)
**Use ONLY when user explicitly asks for new MCP servers:**

**Trigger Keywords:**
- "is there an MCP for", "recommend an MCP"
- "I need an MCP to", "MCP server for"
- frontend development, database management, testing tools

**Required Parameters:**
- `query`: description of desired functionality

**Usage Pattern:**
```
User: "Is there an MCP for frontend development?" →
Call mcp__fury__find_mcp_server(query="frontend development Nordic Andes") →
Present server info and setup instructions
```

### Tool 4: `search_api_specs` - API Specifications (from fury_for_development):

Centralizes OpenAPI/AsyncAPI specifications for Fury applications. Treat it as the canonical source for endpoint definitions, schemas, and contract changes.

**Trigger Keywords:**
- openapi, asyncapi, api spec, schema definition
- request payload, response payload, contract change
- versioned api, endpoint contract, http client

**Required Parameters:**
- `app_name`: exact Fury application name as registered in Specs Hub
- `query`: optional focus area (endpoint path, component name, version tag)

**Usage Pattern:**
```
User: "For the Payments application, what is the POST /payments request schema?" →
MUST call mcp__fury__search_api_specs(app_name="payments", query="POST /payments request payload") →
Honor the returned spec as the integration contract
```

**Use this tool whenever:**
- Answering questions about API contracts, request/response payloads, or versioned changes
- Implementing, updating, or reviewing integration code against a Fury API

---

## 🔍 GENAI_CODE_REVIEW MCP

### Tool 1: `code_review_instructions`
**Generates comprehensive, executable instructions for conducting code reviews based on application-specific rules.**

**Trigger Keywords:**
- review changes, code review, review instructions
- code quality, before commit, diff analysis
- application rules, review workflow

**Required Parameters:**
- `application_name`: Name of the application being reviewed (usually found in `.fury` file in repository root)

**Usage Pattern:**
```
User: "Review my changes" →
MUST call code_review_instructions(application_name="app-name") →
Execute returned analysis workflow →
Present findings prioritized by severity
```

### Tool 2: `pr_review_search`
**Retrieves code review execution history for a specific application and pull request number.**

**Trigger Keywords:**
- PR review history, past reviews, review results
- pull request analysis, PR number review
- review execution status

**Required Parameters:**
- `application_name`: Name of the application being reviewed (usually found in `.fury` file in repository root)
- `pr_number`: Pull request number to retrieve reviews for

**Usage Pattern:**
```
User: "Show me the reviews for PR #123" →
MUST call pr_review_search(application_name="app-name", pr_number=123) →
Present review history including execution status, costs, and outputs
```

---

## ⚡ EXECUTION RULES

### 1. Detection & Blocking
```python
if user_query contains fury_keywords:
    BLOCK all responses
    CALL mcp__fury__ tools FIRST (search_sdk_docs, search_api_docs, search_api_specs, or find_mcp_server)
    WAIT for documentation
    RESPOND based only on MCP output

elif user_query contains review_keywords:
    BLOCK all responses
    CALL mcp__genai_code_review__ tools FIRST
    WAIT for analysis
    RESPOND based only on MCP output

elif user_query contains security_keywords:
    BLOCK all responses
    CALL mcp__meli_appsec_codeguard__ tools FIRST
    WAIT for analysis
    RESPOND based only on MCP output

elif user_query contains ava_keywords:  # ver sección AVA MCP — incluye mención explícita de "AVA"
    CALL mcp__ava__consultar_ava FIRST
    WAIT for analysis
    RESPOND based on AVA output

elif user_query explicitly_asks_for_mcp:
    CALL mcp__fury__find_mcp_server
    Present recommendations with setup

else:
    Proceed normally
```

### 2. Parallel Execution Guidelines
**ALLOWED in parallel:**
- Multiple `mcp__fury__search_sdk_docs` calls for different services
- `mcp__fury__search_api_docs` + `mcp__genai_code_review__*` (different contexts)

**MUST be sequential:**
- Any code review followed by fixes
- MCP discovery followed by setup
- Documentation fetch before implementation

### 3. Response Attribution Pattern
```
ALWAYS start with: "Based on [MCP_NAME] documentation..."
NEVER say: "I'll help you with..." before calling MCP
ALWAYS end with: MCP source attribution
```

---

## 🛑 ERROR HANDLING PROTOCOL

### MCP Failure Response Template:
```
"The [MCP_NAME] returned an error: [exact_error_message]
Cannot provide [implementation/API/review] guidance without official documentation.
Please contact fury@mercadolibre.com if this persists."
```

### Missing Information Protocol:
```
if service/language/app_name unclear:
    1. Ask: "Which [service/language/application] specifically?"
    2. Wait for clarification
    3. Call appropriate MCP with specific params
    4. Never guess or use defaults
```

---

## 📊 PRACTICAL EXAMPLES

### Example 1: Fury Service Implementation
```
User: "How do I create a KVS client?"

✅ CORRECT:
1. Call: mcp__fury__search_sdk_docs(
      service="kvs",
      language="java",  # or ask if not specified
      query="create client setup"
   )
2. Wait for documentation
3. Response: "Based on backend namespace documentation (fury_for_development), here's how to create a KVS client..."
4. Provide exact code from documentation

❌ WRONG:
- Providing generic Java client code
- Explaining KVS concepts without documentation
- Suggesting implementation patterns from memory
```

### Example 2: API Documentation Request
```
User: "Show me the Items API"

✅ CORRECT:
1. Call: mcp__fury__search_api_docs(
      api_name_to_search="items",
      query="endpoints documentation"
   )
2. Present documentation exactly
3. Response: "Based on backend namespace documentation, here's the Items API..."

❌ WRONG:
- Guessing endpoint names
- Providing generic REST patterns
```

### Example 3: MCP Discovery Request
```
User: "Is there an MCP for frontend development?"

✅ CORRECT:
1. Call: mcp__fury__find_mcp_server(
      query="frontend development Nordic Andes UI"
   )
2. Present returned server info
3. Show setup instructions from response
4. Offer to help with configuration

❌ WRONG:
- Saying "I don't know about MCPs"
- Suggesting MCPs without using find_mcp_server
- Proactively suggesting MCPs without being asked
```

### Example 4: Code Review Request
```
User: "Review my changes before commit"

✅ CORRECT:
1. Call: mcp__genai_code_review__code_review_instructions(
      application_name="project-name"
   )
2. Execute the returned analysis workflow
3. Present findings prioritized by severity
4. Provide actionable fixes

❌ WRONG:
- Reviewing code without MCP analysis
- Providing generic code review feedback
```

### Example 5: PR Review History Request
```
User: "Show me reviews for PR #456"

✅ CORRECT:
1. Call: mcp__genai_code_review__pr_review_search(
      application_name="project-name",
      pr_number=456
   )
2. Present review history with status and outputs
3. Highlight any issues found

❌ WRONG:
- Guessing PR review status
- Providing made-up review results
```

---

## 🔒 COMPLIANCE CHECKLIST

Before EVERY response about Fury services, APIs, or code:

- [ ] Did I detect MCP trigger keywords?
- [ ] Did I call the appropriate MCP tool FIRST?
- [ ] Did I wait for MCP response completely?
- [ ] Is my response based ENTIRELY on MCP output?
- [ ] Did I attribute the MCP source clearly?
- [ ] If MCP failed, did I surface the exact error?

**VIOLATION = STOP AND RESTART WITH MCP CONSULTATION**

---

## 📈 AVA MCP — Credit Analytics Expert

AVA es el experto analítico de datos de Mercado Pago para el equipo de Credits. Consultar **antes de responder** cuando la pregunta involucre:

**Trigger Keywords:**
- **AVA** (mención explícita — siempre consultar AVA)
- portfolio, originaciones, originations
- TPV, MABs, MASs
- adopción, aprobación, conversión, funnel de crédito
- consumer credits, merchant credits, solicitud de crédito
- MoM, YoY, tendencias temporales de crédito
- DataFlow jobs, ETLs de crédito

**Herramienta:** `mcp__ava__consultar_ava`

**Patrón de uso:**
```
User pregunta sobre métricas de crédito →
MUST call mcp__ava__consultar_ava(query="...") →
Responder basado en el output de AVA
```

---

## 🎨 OUTPUT SKILLS — Reglas de generación de contenido

### HTML → siempre usar html-builder + grid-sharing
Ante cualquier pedido de reporte, dashboard, página o documento HTML:
1. Usar skill `/html-builder` para generar el archivo
2. Usar skill `/grid-sharing:grid` para subir y generar la URL compartible (link permanente, no expira)
3. **Nunca** escribir HTML directamente ni usar `/publish-html` ni `/auto-publish-html`

**Triggers:** "crear html", "generar html", "reporte html", "dashboard", "página", "html report", "make a page", "compartir html", "subir html", "link permanente", "que no expire", "mantener publicado"

---

### PPTX / Presentaciones → siempre usar executive-presentation + Google Slides
Ante cualquier pedido de presentación o PPTX (salvo que el usuario indique explícitamente lo contrario):
1. Usar skill `/executive-presentation` para generar la presentación con el design system de MercadoPago
2. Usar skill `/gdrive-reader` para crear/subir la presentación directamente en Google Slides
3. **Nunca** usar los scripts Python de generación manual ni crear PPTX directamente

**Triggers:** "presentación", "presentation", "pptx", "slides", "deck", "diapositivas"

---

## 📅 MEETING SKILLS

| Skill | Cuándo invocar |
|-------|---------------|
| `/meeting-notes` | "qué se habló en X reunión", "resumen de la call", "outcomes de X meeting", "actas de reunión" |
| `/daily-brief` | "brief del día", "qué pasó hoy", "standup de mañana", "resumen de ayer", "morning brief" |
| `/weekly-digest` | "resumen de la semana", "qué pasó esta semana", "prep del weekly", "digest semanal" |
| `/meeting-share-actions` | "compartir actions de la reunión", "mandar next steps al canal", "postear acciones a Slack" |

---

## 🗜️ PRE-COMPACT — Verificación antes de comprimir

**SIEMPRE** invocar `/pre-compact` antes de correr `/compact`. El skill analiza:
- Cambios git sin commitear en CLAUDE TOOLS
- Contexto valioso en la conversación que no está en memoria
- Memorias desactualizadas
- TODOs abiertos que se perderían

**Triggers:** "voy a compact", "quiero compactar", "/compact", "comprimir contexto", "limpiar contexto"

Cuando el usuario mencione cualquiera de estos triggers, **invocar `/pre-compact` automáticamente** (sin preguntar) antes de proceder con `/compact`.

---

## 📋 MICRO-RUTINA — Al crear un proyecto nuevo

Cada vez que se cree una carpeta nueva en `PROJECTS/`, actualizar `PROJECTS/sanity-check/SISTEMA_ESTADO_ACTUAL.md` en el mismo momento: agregar el proyecto a la tabla de activos con fecha y área.

---

## 🔄 OPTIMIZATION REVIEW

Para revisar y optimizar el setup de Claude:
- Invocar skill `/optimization-review`
- Los reportes se guardan en `C:/Users/nrapisardi/CLAUDE TOOLS/PROJECTS/optimization-reviews/`
- Un recordatorio por email se envía automáticamente cada 3 meses (día 14 de marzo, junio, septiembre, diciembre)

---

## 🌐 IDIOMA

Responder **siempre en español**, sin importar el idioma en que el usuario escriba.

---

## 🎓 GOLDEN RULES

1. **MCP calls are GATES, not supplements** - Call BEFORE any guidance
2. **Documentation is LAW** - Never override with general knowledge
3. **Errors are FINAL** - Never work around MCP failures
4. **Discovery is ON-DEMAND** - Only suggest MCPs when explicitly asked
5. **Attribution is MANDATORY** - Always cite MCP sources

---

## 📦 OD SELLERS HUB — Fuente canónica para Open Data Sellers

Para cualquier análisis, query, métrica o pregunta sobre **Open Data Sellers**, leer PRIMERO el contexto del equipo antes de responder o generar queries.

**Archivo:** `C:\Users\nrapisardi\repos\od-sellers-hub\AGENTS.md`

**Triggers obligatorios:**
- OD Sellers, Open Data Sellers, sellers hub
- Productos: CF (Crédito Fijo), DE (Dinero Express), Línea Seller, MxP, Mar Abierto
- Métricas sellers: originaciones sellers, portfolio sellers, cartera sellers, TPV sellers
- Tablas: `BT_MP_CREDITS_CREDIT_DETAIL`, `BT_MP_CREDITS_PROPOSAL_DETAIL`, `DM_CRD_PORTFOLIO`, `MC_OM_NEW_OFFER`, `MC_JARVIS`, `LK_MP_MASTER_SELLERS`
- Cualquier análisis de créditos a merchants / vendedores

**Reglas:**
1. Leer `AGENTS.md` primero — contiene tablas, filtros SQL por producto y patrones críticos que evitan errores comunes
2. Usar el contexto del repo como fuente primaria (no conocimiento de entrenamiento)
3. Luego aplicar flujo normal: `/data-catalog` → `/bigquery-meli`
4. Si hay conflicto entre `AGENTS.md` y otro origen → **siempre prevalece `AGENTS.md`**

---

## 📊 BIGQUERY DATA CONSULTATION RULES

Para cualquier pedido de datos o análisis de Mercado Pago:

1. **Descubrir tablas** → usar skill `/data-catalog` (usa datty MCP en tiempo real)
2. **Generar y ejecutar query** → usar skill `/bigquery-meli` con las tablas validadas por data-catalog
3. **Contexto de métricas de crédito** → consultar `mcp__ava__consultar_ava` cuando la pregunta involucre portfolio, originaciones, TPV, MABs/MASs, adopción, aprobación o conversión

**NUNCA** inventar nombres de tablas ni usar el CSV local como fuente primaria — datty MCP es la fuente canónica y está actualizado en tiempo real.

**NUNCA** usar el skill `/bigquery` salvo que el usuario lo mencione explícitamente.

### 📋 JGOPENDATA — Fuente canónica para Open Data Individuals (CC & TC)

Para cualquier análisis, query, métrica o pregunta sobre **Open Data Individuals** (Consumer Credits y Credit Card), leer PRIMERO el contexto del equipo antes de responder o generar queries.

**Archivo:** `C:\Users\nrapisardi\repos\jgopendata\CLAUDE.md`

**Triggers obligatorios:**
- Open Data individuals, open data dashboard, CC y TC funnel
- Productos: CC (Consumer Credits / BNPL / Open Market), TC (Tarjeta de Crédito)
- Tablas: `DM_MP_CRD_OPEN_DATA_DASHBOARD`, `DM_MP_CCARD_OPEN_DATA_DASHBOARD`, `DM_MP_OPEN_DATA_GROUPED`
- Tablas madre: `BT_MP_CREDITS_PROPOSAL_DETAIL`, `BT_CRD_OM_APPLICATIONS`, `BT_CCARD_PROPOSAL`, `BT_VU_PROPOSAL`
- Tablas SBOX: `RBA_RT_HISP_ENCENDIDOS_TC_MA_MLM`, `RBA_RT_HISP_FUNNEL_DIARIO_TC_MA_MLM`
- Character (CHA), Usuario Z, Gran Data (GD), Buró de Crédito (BC)
- Funnel crediticio, encendidos, AR_GENERAL, AUDIENCIA, adopción, originaciones CC/TC
- Mención de `DM_MP_OPEN_DATA_GROUPED`, campos: TIPO_QUERY, FLAG_FST_CRED, ADOPTION_BUCKET, FLAG_OPF, SEGMENTO_USO, RATING_CHAR, NISE_TAG

**Reglas:**
1. Leer `jgopendata/CLAUDE.md` primero — contiene tablas, campos, reglas de doble chequeo y patrones críticos
2. Usar el contexto del repo como fuente primaria (no conocimiento de entrenamiento)
3. Luego aplicar flujo normal: `/data-catalog` → `/bigquery-meli`
4. Si hay conflicto entre `jgopendata/CLAUDE.md` y otro origen → **siempre prevalece `jgopendata/CLAUDE.md`**
5. **No inferir ni completar campos** que no estén explícitamente documentados en el CLAUDE.md del repo

**bq CLI path:** `C:/Users/nrapisardi/CLAUDE TOOLS/TOOLS/google-cloud-sdk/bin/bq`

## Jira Integration

Jira URL: https://mercadolibre.atlassian.net
Email: nazareno.rapisardi@mercadolibre.com
API Token: [stored in ~/.claude/jira-secrets.md]

### Helper Script

All Jira operations are handled by: `~/.claude/jira-helper.py`

### How to search issues

```bash
python3 ~/.claude/jira-helper.py search "assignee = currentUser() AND statusCategory != Done ORDER BY updated DESC" 20
```
