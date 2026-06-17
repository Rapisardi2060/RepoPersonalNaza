# Memory Index

| File | Type | Description |
|------|------|-------------|
| [user_profile.md](user_profile.md) | user | Rol, equipo, stack y preferencias de Nazareno |
| [project_active.md](project_active.md) | project | Proyectos activos en CLAUDE TOOLS |
| [feedback_workflow.md](feedback_workflow.md) | feedback | Reglas de workflow data/BQ preferidas |
| [reference_tools.md](reference_tools.md) | reference | Paths, MCPs y skills clave del entorno |
| [feedback_gcloud_windows.md](feedback_gcloud_windows.md) | feedback | gsutil del sistema falla en Windows — usar gcloud storage cp del SDK local en TOOLS/ |
| [project_estrategia_tc_z.md](project_estrategia_tc_z.md) | project | HTML Estrategia TC Usuarios Z — Grid doc_id, estructura slides, datos Over30 y modelos (v4, 2026-03-31) |
| [project_porotos_tracker.md](project_porotos_tracker.md) | project | Porotos Tracker — Grid doc_id `01KN2VCMFVCWYKNF9KWSDQ953T`, GRID.state, sin GitHub sync |
| [project_od_daily_report.md](project_od_daily_report.md) | project | od_daily_report: Task Scheduler abolido (2026-05-11), shortcut desktop + toast lunes 13:00, tareas viejas deshabilitadas |
| [project_od_sellers_hub.md](project_od_sellers_hub.md) | project | od-sellers-hub clonado en repos/, AGENTS.md en raíz, hook git pull automático al mencionar OD Sellers |
| [project_tc_adoption_comparacion.md](project_tc_adoption_comparacion.md) | project | TC Adoption Comparacion v12.3 — toggle Behaviour Rating (CHA TC BC) MLB, 4 tabs, scripts BQ, análisis brecha MLB vs MLM |
| [feedback_charts_comparativos.md](feedback_charts_comparativos.md) | feedback | Charts siempre side-by-side o con gap explícito, nunca métricas combinadas, siempre evolución temporal |
| [feedback_slack_digest.md](feedback_slack_digest.md) | feedback | Slack digests: priorizar siempre novedades de Skills, MCPs y features de Claude en sección destacada |
| [project_notepad_pro.md](project_notepad_pro.md) | project | Notepad Pro v4 — PROJECTS/ + Grid `01KNZ7ME9NGG3MRG3A7ZV4V77A`, usa window.GRID.state exclusivamente (sin localStorage) |
| [feedback_grid_no_localstorage.md](feedback_grid_no_localstorage.md) | feedback | Grid rechaza HTMLs con localStorage/sessionStorage — usar solo window.GRID.state |
| [project_bnpl_adopcion.md](project_bnpl_adopcion.md) | project | BNPL Adopción D0-D20 — dashboard adopción Consumer Credits MLB por segmento/producto, Grid doc_id `01KNSZ89EZ7R94MVABA2JB5AHK` |
| [feedback_pl_tabla_correcta.md](feedback_pl_tabla_correcta.md) | feedback | Universo PL: usar DM_MP_CREDITS_PROP_BY_SNAPSHOT (no PROPOSAL_DETAIL) — diferencia 35x en volumen |
| [project_od_strategic_reports.md](project_od_strategic_reports.md) | project | od_strategic_reports: scheduler lunes+día1 13:00, node directo (bypass bash -lc), StartWhenAvailable, Grid doc_ids |
| [feedback_claude_cli_scheduler.md](feedback_claude_cli_scheduler.md) | feedback | claude.cmd falla en Task Scheduler (rc=1 vacío) — usar node directo en lugar de claude.cmd |
| [project_roadmap_tc_bnpl.md](project_roadmap_tc_bnpl.md) | project | Roadmap TC & BNPL 2026 — full screen, bullets desplegables/editables/checkbox, GRID.state `roadmap-tc-bnpl-details`, Grid `01KP45X7884EZH28V67MCJZ1X3` |
| [project_control_tower.md](project_control_tower.md) | project | Control Tower OD Cross 2026 — Grid doc_id `01KN00W0HVKT1KG060CFK585XH`, GRID.state, changelog |
| [project_od_value_analysis.md](project_od_value_analysis.md) | project | OD Value Analysis MLB v17 + MLM v2 + Lite. Simulador modelo completo: MARGINAL_QUALITY_FACTOR=0.65, GT30_GROUPS 4 buckets, toggle ≤D30. G1-G5 historia usuario. |
| [feedback_no_assumptions.md](feedback_no_assumptions.md) | feedback | No usar assumptions cuando hay data empírica accesible en BQ; proyecciones solo si se explicita o no hay data |
| [feedback_od_d30_genuine.md](feedback_od_d30_genuine.md) | feedback | OD Genuino = credito ≤D30 post-encendido; >D30 es atribucion dudosa (posible Prescored) |
| [reference_user_activity_tables.md](reference_user_activity_tables.md) | reference | Tablas BQ de MAU (DM_MP_SUMMARY_FINTECH_CORE) y Buyer ML (BuyersSegmentation_PH, join BUYERS_BOTH) |
| [project_cc_ranking.md](project_cc_ranking.md) | project | CC Ranking — seguimiento Claude diario, campana nrapisardi, template Grid `01KNPQ8E2MKDRTTWY7BAZ63RW1`, on-demand |
| [feedback_grid_iframe.md](feedback_grid_iframe.md) | feedback | Grid iframe bloquea confirm()/alert() — usar confirmación inline (doble-click) |
| [reference_gmail_filters.md](reference_gmail_filters.md) | reference | Filtros Gmail para minutas Mar Abierto — MLB (Will/Stephen) y MLM (Oswaldo) configurados 2026-04-14 |
| [feedback_doc_structure.md](feedback_doc_structure.md) | feedback | Docs C-suite: argumento central primero, evidencia de soporte como anexo al final |
| [feedback_retention_complement.md](feedback_retention_complement.md) | feedback | Siempre incluir retención junto a adopción/incrementalidad; preferir simuladores dinámicos sobre estáticos |
| [feedback_od_sat_belvo_approval.md](feedback_od_sat_belvo_approval.md) | feedback | Tasa aprobación SAT/Belvo MLM: INNER JOIN sat_users (belvo 24m), CREDITS_APPLICATION_STATUS/APPLICATION_RESULT, COUNT(*), FLAG_RECURRING=false estricto |
| [feedback_opf_mlm.md](feedback_opf_mlm.md) | feedback | OPF (Open Finance) no existe en MLM — omitir en análisis de México, solo aplica a MLB |
| [feedback_bq_windows_execution.md](feedback_bq_windows_execution.md) | feedback | BQ en Windows: usar Python subprocess shell=True + input=sql — cmd/c stdin redirect cuelga indefinidamente |
| [reference_cartera_activa_bq.md](reference_cartera_activa_bq.md) | reference | Cartera activa: CRD_CREDIT_FINISH_DATE_ID en BT_MP_CREDITS_CREDIT_DETAIL, join con DM_CRD_PORTFOLIO via CRD_CREDIT_ID |
| [feedback_od_strategic_style.md](feedback_od_strategic_style.md) | feedback | od_strategic_reports: prompt dato-primero, prohibir lirismo ("colapsa", "arrastra", "paradoja") — insight box = dato → acción |
| [feedback_soluciones_efectivas.md](feedback_soluciones_efectivas.md) | feedback | Proponer siempre la solución más efectiva por defecto, no la más simple — ej: dato compartido → GRID.state, no localStorage |
| [feedback_grid_csp_slack.md](feedback_grid_csp_slack.md) | feedback | Grid CSP bloquea fetch externo → form submission a iframe oculto. GRID.state 413 → gzip CompressionStream |
| [project_bnpl_od_individuals.md](project_bnpl_od_individuals.md) | project | Adoption BNPL — Dashboard MLB+MLM con toggle, Grid `01KPR3S15G7Z41AS7SB2FAHM1Y`, adopción ≤30d, OPF, Rating×NISE, monto buckets |
| [reference_sow_gtw_pos.md](reference_sow_gtw_pos.md) | reference | Share of Wallet GTW: tablas+lógica para clasificar txs en TCMP/Broad Data/Outros. Doc completo en PROJECTS/open-data-catalog/SOW_POS_CLASSIFICATION.md |
| [project_od_sellers_opf.md](project_od_sellers_opf.md) | project | OD Sellers × OpF dashboard — Grid `01KPPNE1T3CGW52FHQ6TYMC7Z5`, v2 corregido, AVA thread `bfa7eba8` |
| [reference_opf_tables.md](reference_opf_tables.md) | reference | Tablas OpF en BQ: IT_TAGGED/UNIFICATED con TPV_TYPE pero corte ~Feb 2026 (en revisión); raw/enriched tienen datos frescos sin POS |
| [feedback_od_om_flag.md](feedback_od_om_flag.md) | feedback | CF/DE son productos no canales OD — OM_FLAG=True en BT_VU_PROPOSAL define OD genuino; primera consulta = ROW_NUMBER()=1 |
| [reference_cha_tc_bc.md](reference_cha_tc_bc.md) | reference | CHA TC BC: LK_CRD_OM_EVALUA_CONDITION_CREDIT_CARD.PREV_RATING, join via EVALUATION_ID=PREV_EVALUATION_ID, solo MLB |
| [reference_opf_bq_schemas.md](reference_opf_bq_schemas.md) | reference | Schemas BT_CRD_BURO_CREDITO_OPT_IN (partición OPT_IN_DATE/DATE, CUS_CUST_ID) y BT_CRD_OM_APPLICATIONS (CUS_CUST_ID_BORROWER, sin partición) |
| [feedback_opf_q6_bug.md](feedback_opf_q6_bug.md) | feedback | OPT_IN_DATE es DATE → usar DATE_DIFF en días (no TIMESTAMP_DIFF); 72hs proxy = ≤3 días |
| [feedback_laptop_scheduler.md](feedback_laptop_scheduler.md) | feedback | Schedulers complejos en laptop insostenibles — solución final: shortcut desktop + toast mínimo (sin Python en Task Scheduler) |
| [project_broad_data_marketing.md](project_broad_data_marketing.md) | project | Broad Data Marketing — inventario BQ de campos para perfilar compradores desde txs POS/Online. Grid `01KQW6Q1X2GNK09E0D1ZGRT03R` |
| [feedback_ma_mar_abierto.md](feedback_ma_mar_abierto.md) | feedback | MA = Mar Abierto (Open Data), NO Mercado Adelanto — AVA confunde el término al leer códigos MA_CON_MLM |
| [reference_od_mlm_products.md](reference_od_mlm_products.md) | reference | Productos OD MLM: MA_CON_MLM (activo), MICRO_MA_CON_MLM (legacy), PER_CON_MLM_1 (PL), CON_MLM_DE (excluir). Curvas BQ AVA thread fff2ba89. |
| [feedback_ls_bq_filter.md](feedback_ls_bq_filter.md) | feedback | LS en CREDIT_DETAIL: usar CRD_PRODUCT_ID LIKE 'CHECKOUT_%_MA'/'FUNDING_%_MA', NO CRD_PROP_MODALITY_ID (infla 40-50x) |
| [reference_jgopendata.md](reference_jgopendata.md) | reference | jgopendata repo — fuente canónica Open Data Individuals (CC & TC), CLAUDE.md en repos/jgopendata/ |
| [feedback_presentation_titles.md](feedback_presentation_titles.md) | feedback | No usar títulos líricos o fancy en presentaciones ejecutivas — directos y factuales |
| [project_mlm_tc_trafico_landings.md](project_mlm_tc_trafico_landings.md) | project | [MLM-TC] Trafico Landings (Plata Model) — 10 slides v7, Grid `01KSWWM5EP9C0AM7JMQT90MT49`, upload = Python urllib (curl falla con brackets) |
| [feedback_curl_brackets_path.md](feedback_curl_brackets_path.md) | feedback | curl falla con `[brackets]` en path (exit 6) — usar Python urllib multipart para uploads a Grid |
| [feedback_powershell_curl_grid.md](feedback_powershell_curl_grid.md) | feedback | PowerShell + curl.exe a Grid: usar `--% ` stop-parsing token o el JSON llega malformado |
| [feedback_html_patch_scripts.md](feedback_html_patch_scripts.md) | feedback | Editar HTMLs complejos con Python: escribir script a Temp/patchN.py y ejecutar — nunca heredoc en Bash |
| [feedback_grid_baked_state.md](feedback_grid_baked_state.md) | feedback | Grid iframe bloquea fetch cross-origin — usar BAKED_STATE embebido en HTML; sync = Claude re-sube el archivo |
| [project_roadmap_semaforo.md](project_roadmap_semaforo.md) | project | Roadmap Semáforo completo (`01KQJ3...`) + Resumen (`01KT4T...`) — sync resumen = pedir a Claude |
| [project_clevel_brief_od.md](project_clevel_brief_od.md) | project | Brief OD Credits — Grid `01KT4VG0YKPKNK6AHDFGMDR07J`, `brief-od-credits.html`, 4 tabs: Talking Points / Deploys (A-H) / Broad Data / Caso MLB |
| [feedback_slides_no_inferred_content.md](feedback_slides_no_inferred_content.md) | feedback | Slides ejecutivas: solo contenido provisto explícitamente por el usuario — nunca inventar ni inferir bullets |
| [reference_python_windows.md](reference_python_windows.md) | reference | Python en Windows: usar path absoluto `AppData\Local\Programs\Python\Python313\python.exe` — python3 falla en PS non-interactive |
| [feedback_git_gpgsign.md](feedback_git_gpgsign.md) | feedback | GPG agent no disponible en sesión automatizada → usar `git -c commit.gpgsign=false` con autorización del usuario |
| [project_ai_impact_reports.md](project_ai_impact_reports.md) | project | AI Impact Reports equipo Individuals Credits — Grid doc_ids individuales (Naza) y del equipo + doc_ids de Juana/Nico/Sol |
| [project_learning_engine_testeos.md](project_learning_engine_testeos.md) | project | Learning Engine Backlog Testeos — Grid `01KR2WATKJYFWHXFJWHKZS7NNZ`, Tarjeta (7) + BNPL (13), tracking brunprado/emguerra/mchekherdemi |
| [feedback_grid_view_audience_wildcard.md](feedback_grid_view_audience_wildcard.md) | feedback | Grid view_audience no soporta `["*"]` como wildcard — siempre especificar user IDs explícitos (max 50) |
| [project_od_team_orgchart.md](project_od_team_orgchart.md) | project | OD Team Org Chart — Grid `01KV8ZWF81BDT0J5358EE4912E`, estructura Individuals+Sellers, scopes por persona, light mode |
| [project_scopes_interactive.md](project_scopes_interactive.md) | project | Redistribución Scopes Tomi/Martu — Grid `01KQFJ6M7GDV3E1VRXYSWQTTK3`, Tomi 11 items (incl. MLA), Martu 8 items |
| [feedback_cc_recurrence_methodology.md](feedback_cc_recurrence_methodology.md) | feedback | CC_RECURRENCE = métrica cohort (créditos/cohort_size, incluye churn) — NO per-active-user; intensidad flat, churn explica 95%+ |
| [project_convivencia_cf_od.md](project_convivencia_cf_od.md) | project | Convivencia CF/OD — 3 bloqueantes Admin Unificado, casuística OD (R$500M/mes, 300K users), 4 hitos flujo mejora H1 2027 |
| [feedback_gslides_api.md](feedback_gslides_api.md) | feedback | Google Slides API: alignment=START/END, outline propertyState NOT_RENDERED, quota project meli-bi-data, PowerShell r: trap |
