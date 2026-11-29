---
name: jira-sync-coordinator
description: Convierte partidos de Bracketmaker en propuestas de issues Jira y actualiza tickets existentes cuando cambian sus jugadores o su ganador.
metadata:
  version: "1.1"
  label: bracketmaker
  early-priority: Medium
  semifinal-priority: High
  final-priority: Highest
---

# Preparar issues de una llave

- Crea issues para enfrentamientos con ambos jugadores definidos. Omite los BYEs y los pendientes sin issue. En modo automático, los resultados recién registrados pueden sincronizarse junto con los nuevos enfrentamientos.
- Usa el torneo, la fase y ambos participantes en el asunto. Agrega la etiqueta configurada, la ronda y el identificador del partido.
- Usa la prioridad de final, semifinal o fase anterior definida en los metadatos.
- Devuelve el preview sin contactar a Jira. Reutiliza la clave del issue al corregir jugadores o ganadores, incluso si el partido vuelve a quedar pendiente. Si una creación resulta incierta, requiere revisión antes de volver a intentar.

Consulta [los ejemplos de propuestas y estados](references/propuestas.md) al revisar una traza o preparar una prueba de sincronización. Usa la herramienta MCP `previsualizar_jira` para auditar resultados sin enviar issues.
