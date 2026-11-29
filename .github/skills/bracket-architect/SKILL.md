---
name: bracket-architect
description: Valida participantes y calcula llaves de eliminación directa con cabezas de serie y BYEs al crear o auditar un torneo de Bracketmaker.
metadata:
  version: "1.1"
  deduplicate: "true"
  seeding: random
---

# Construir o auditar una llave

1. Normaliza Unicode (NFC) y espacios. Compara los nombres sin distinguir mayúsculas y conserva la primera aparición si `deduplicate` está activo. Si está desactivado, rechaza duplicados.
2. Exige al menos tres participantes distintos. En modo `random`, sortea una vez el orden de siembra y guárdalo. Los modos `input` y `reverse-input` conservan el orden de entrada y su inverso, respectivamente.
3. Redondea el total a la siguiente potencia de dos. Refleja las parejas de semillas al duplicar el árbol y asigna los huecos a las primeras semillas del sorteo.
4. Propaga el ganador del BYE a la siguiente ronda. Audita el orden guardado sin volver a sortear. La llave debe tener exactamente P − N BYEs y P − 1 nodos.

Para validar una implementación o explicar el sorteo, consulta [los casos de referencia](references/casos.md). Para ensayar sin persistir un torneo, usa la herramienta MCP `simular_llave`.
