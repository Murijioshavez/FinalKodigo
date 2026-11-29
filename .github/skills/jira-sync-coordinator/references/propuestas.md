# Propuestas y estados de Jira

| Fase | Metadato que asigna prioridad | Ejemplo de asunto |
| --- | --- | --- |
| Cuartos o fase anterior | `early-priority` | Copa de seis \| Cuartos \| D vs E |
| Semifinal | `semifinal-priority` | Copa de seis \| Semifinal \| A vs D |
| Final | `final-priority` | Copa de seis \| Final \| A vs C |

Comprueba que cada propuesta incluya la etiqueta base, la etiqueta `round-N` y un identificador `bm-<torneo>-<partido>`. La vista previa con seis inscritos genera dos propuestas con la llave recién creada. Los pases automáticos y los partidos sin rivales definidos quedan fuera.

Cuando una corrección cambie un partido que ya tiene un issue, conserva su clave. Si el nuevo rival está pendiente, usa «Por definir» en el asunto. Ante una creación incierta, utiliza la etiqueta del partido para revisar Jira antes de reintentar.
