# Unidentified Sellers — CLAUDE.md

Instrucciones específicas del proyecto. Actualizar después de cada intervención significativa.

## Qué es este proyecto

Presentación ejecutiva sobre la iniciativa de créditos para sellers en el momento
de registro/onboarding en México. Usa Bureau de Crédito (BC Score + RdC),
Mobile Device y Gran Data para scorear sellers con actividad casi nula.

**Objetivo:** El seller nace con crédito = ventaja competitiva.

## Audiencia

- Equipos de Producto de Landings (México)
- Equipos de Registro y Onboarding (México)
- Stakeholders de Credits for Sellers

## Estructura

```
unidentified_sellers/
├── presentations/    # PPTXs finales
│   └── Unidentified_Sellers_Final.pptx  ← versión canónica (23 slides)
├── html/             # Versiones HTML interactivas
├── content/
│   └── Unidentified_Sellers_Content.txt  ← fuente de verdad del contenido (790 líneas)
└── README.md
```

## Flujos documentados

- **Post-registro:** DDP → RFC/CURP → KYC → Congrats → Home/Upsell
- **Pre-registro:** Formulario Express → Evaluación → Resultado → Onboarding → Confirmación
- **Tabla resumen:** comparativa PF vs PJ, Post vs Pre Registro

## Timeline

- **Q2 2025:** Alineación + Definición de specs
- **Q3 2025:** Launch Post-Registro (Jul) + Launch Pre-Registro (Ago)
- **Q4 2025:** Iteración con Gran Data + Integración SAT

## Reglas al trabajar en este proyecto

- El contenido base siempre es `content/Unidentified_Sellers_Content.txt`
- Para regenerar la presentación: usar skill `/executive-presentation`
- Para la versión HTML interactiva: usar skill `/html-builder` + `/publish-html`
- Este proyecto está en ejecución — no es un análisis terminado
- **Actualizar este CLAUDE.md** después de cada cambio significativo: timeline, flujos, nuevas versiones

## Cambios implementados

_(registrar aquí cada iteración relevante)_

## Pendiente

_(registrar aquí próximos pasos identificados)_
