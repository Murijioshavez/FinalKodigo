# Casos de referencia

| Jugadores | Plazas | BYEs | Partidos que empiezan listos | Nodos totales |
| ---: | ---: | ---: | ---: | ---: |
| 4 | 4 | 0 | 2 | 3 |
| 5 | 8 | 3 | 1 | 7 |
| 6 | 8 | 2 | 2 | 7 |
| 7 | 8 | 1 | 3 | 7 |
| 8 | 8 | 0 | 4 | 7 |
| 10 | 16 | 6 | 2 | 15 |
| 16 | 16 | 0 | 8 | 15 |

Con las semillas `A, B, C, D, E, F`, los BYEs corresponden a A y B. La primera ronda tiene los emparejamientos `A–BYE`, `D–E`, `B–BYE` y `C–F`. Comprueba que los ganadores de los BYEs ya aparezcan en las semifinales.

Para demostrar deduplicación, simula con `Ana`, `ana`, `Beto` y `Cris`. Con `deduplicate: "true"` deben quedar tres jugadores y un BYE. Con `deduplicate: "false"` debe fallar la validación.
