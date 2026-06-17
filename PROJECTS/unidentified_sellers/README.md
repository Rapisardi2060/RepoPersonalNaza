# Unidentified Sellers - México Q3 2025

Presentación ejecutiva sobre la iniciativa "Unidentified Sellers" para ofrecer créditos a sellers en el momento de su registro/onboarding.

## Descripción

Iniciativa para scorear a sellers con actividad casi nula, aprovechando datos de:
- Bureau de Crédito (BC Score + RdC)
- Mobile Device
- Gran Data

**Objetivo:** El seller nace con crédito = ventaja competitiva

## Estructura del Proyecto

```
unidentified_sellers/
├── presentations/     # Archivos PowerPoint finales
│   ├── Unidentified_Sellers_Final.pptx        (23 slides - Versión completa)
│   ├── Unidentified_Sellers_Clean.pptx
│   ├── Unidentified_Sellers_v2.pptx
│   └── Unidentified_Sellers_Presentation.pptx
├── html/             # Versiones HTML interactivas
│   ├── Unidentified_Sellers_Presentation.html
│   └── Unidentified_Sellers_Print.html
├── content/          # Contenido base en texto
│   └── Unidentified_Sellers_Content.txt       (790 líneas con todo el contenido)
└── README.md         # Este archivo
```

## Presentación Principal

**Archivo:** `presentations/Unidentified_Sellers_Final.pptx`

### Estructura (23 slides):

#### BLOQUE 1 - El Por Qué (3 slides)
1. Portada
2. ¿Cómo funcionamos hoy?
3. La Oportunidad

#### BLOQUE 2 - El Cómo (15 slides)

**Sub-flujo A: POST-REGISTRO** (6 slides)
- Overview
- Paso 1: Declaración de Privacidad (DDP)
- Paso 2: El Bifurcador RFC/CURP
- Paso 3: Onboarding y KYC
- Paso 4: El "Congrats"
- Paso 5: Home y Upsell
- Tabla Comparativa PF vs PJ

**Sub-flujo B: PRE-REGISTRO** (6 slides)
- Overview
- Paso 1: Formulario Express
- Paso 2: Spinner de Evaluación
- Paso 3: Resultado (Aprobado/Rechazado)
- Paso 4: Onboarding Guiado
- Paso 5: Confirmación y Upsell

**Sub-flujo C: TABLA RESUMEN** (1 slide)
- Tabla Comparativa Post vs Pre Registro

#### ADICIONALES (5 slides)
- Complejidades Técnicas
- Roadmap Técnico
- Métricas de Éxito
- Next Steps
- Cierre

## Regenerar Presentación

Para regenerar la presentación desde cero:

```bash
cd c:\Users\nrapisardi\tools\presentation_generators
python generate_unidentified_sellers.py
# Output: Unidentified_Sellers_Final.pptx
```

## Audiencia

- Equipos de Producto de Landings (México)
- Equipos de Registro y Onboarding (México)
- Stakeholders de Credits for Sellers

## Timeline

- **Q2 2025:** Alineación + Definición de specs
- **Q3 2025:** Launch Post-Registro (Julio) + Launch Pre-Registro (Agosto)
- **Q4 2025:** Iteración con Gran Data + Integración SAT
