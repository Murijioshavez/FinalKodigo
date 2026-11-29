# Bracketmaker

Bracketmaker es una app para armar torneos de eliminación directa, ir anotando quién gana cada cruce y dejar listos los tickets en Jira sin tener que hacerlo a mano. Con tu cuenta puedes generar una llave al instante pegando tu propia lista, o abrir un torneo público para que la gente se vaya inscribiendo sola. El motor se encarga de sortear la siembra con los jugadores reales y calcular cuántas rondas y pases directos (`BYEs`) hacen falta. Eso sí, necesitas al menos 3 personas distintas para arrancar.

## Cómo está armado por dentro

Para que todo estuviera ordenado y fácil de mantener, dividí el proyecto en capas bien separadas:

| Capa | De qué se encarga |
| --- | --- |
| Vue 3, Vue Router y Tailwind | Toda la parte visual: el listado, el formulario para elegir cuántos jugadores entran y autogenerar nombres, el árbol de llaves y el panel de las skills. Reutilicé las pantallas base que saqué de Stitch y las adapté para que se vean bien tanto en celular como en compu. |
| `api/index.py` y `api/routers/` | La entrada principal en FastAPI, los permisos CORS, los endpoints REST y la documentación interactiva. |
| `api/models/` | Los esquemas con Pydantic para validar que los datos de torneos, partidos, ganadores y trazas no lleguen rotos. |
| `api/services/` | El corazón del proyecto: la lógica de los torneos, las cuentas, el algoritmo matemático de las llaves, el lector de skills y la conexión con la API REST v3 de Jira. |
| `api/core/` | La lectura de variables de entorno con Pydantic Settings y los conectores para guardar datos en SQLite (en local) o en Supabase (en producción). |
| `api/mcp_server.py` | El servidor montado con el SDK oficial de MCP que expone las mismas herramientas de simulación y auditoría del agente. |
| `supabase_schema.sql` | El script con las tablas, permisos, políticas RLS y la función transaccional para guardar todo en la base de datos. |

El frontend hace peticiones a rutas relativas bajo `/api`. Cuando trabajas en local, Vite redirige esas llamadas directo a FastAPI; ya subido en Vercel, una función serverless de Python atiende `/api` mientras que el compilado de Vue se encarga de todas las vistas de la web.

Si quieres comparar cómo quedó la migración desde el diseño inicial de Stitch, ahí siguen el [formulario original](stitch_bracketmaker_tournament_dashboard/bracketmaker_create_tournament/code.html) y la [vista original de la llave](stitch_bracketmaker_tournament_dashboard/bracketmaker_bracket_view/code.html). En Vue, `TournamentCreate.vue` tomó el lugar del formulario estático, `BracketTree.vue` dibuja las conexiones entre partidos y `TournamentDetail.vue` le sumó la lógica de los BYEs, el avance de ganadores y el panel del agente.

### La matemática detrás de las llaves

Primero se limpian los nombres y se quitan repetidos; luego se sortea el orden de entrada y se guarda en `participants`. Si tienes $N$ jugadores, buscamos $P$, que es la potencia de 2 más cercana hacia arriba. En total la llave tendrá $P - 1$ partidos (nodos) y repartirá $P - N$ pases directos (`BYEs`) en la primera ronda. Por ejemplo, si hay 8 plazas, los cruces siguen el orden clásico reflejado: `1, 8, 4, 5, 2, 7, 3, 6`. Todo partido con `BYE` avanza a su jugador automáticamente, y los cruces de las rondas siguientes pasan de `pending` a `ready` en cuanto tienen a sus dos rivales definidos. En la pantalla se van marcando los ganadores y al final de la llave aparece el nombre del campeón.

| Participantes | Plazas | BYEs | Partidos iniciales listos | Nodos totales |
| ---: | ---: | ---: | ---: | ---: |
| 3 | 4 | 1 | 1 | 3 |
| 4 | 4 | 0 | 2 | 3 |
| 5 | 8 | 3 | 1 | 7 |
| 6 | 8 | 2 | 2 | 7 |
| 7 | 8 | 1 | 3 | 7 |
| 8 | 8 | 0 | 4 | 7 |
| 10 | 16 | 6 | 2 | 15 |
| 16 | 16 | 0 | 8 | 15 |

Cada vez que se guarda un resultado, el sistema revisa la revisión actual del torneo para que nadie pise datos viejos. Si te equivocaste al marcar quién ganó, solo tienes que hacer clic en el otro jugador dentro de la tarjeta del partido: Bracketmaker recalcula toda la rama hacia adelante y limpia los resultados de los cruces siguientes que dependían de ese cambio. Si vuelves a mandar al mismo ganador, la operación es idempotente y no rompe nada.

## Cómo correrlo en tu compu

Necesitas tener instalado Python 3.12, Node.js 22 (o más reciente) y npm. Abre una terminal en la raíz del proyecto y corre esto (si ya tienes tu `.env` armado, no te lo va a sobrescribir):

```powershell
if (!(Test-Path .env)) { Copy-Item .env.example .env }
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python -m uvicorn api.index:app --reload

```

Abre una segunda terminal para levantar el frontend:

```powershell
npm --prefix frontend ci
npm --prefix frontend run dev

```

Con ambos corriendo, ya puedes entrar a [la portada local](http://localhost:5173), ir directo al [dashboard de torneos](http://localhost:5173/torneos) o curiosear la documentación de la API en [Swagger](http://127.0.0.1:8000/api/docs) y [ReDoc](http://127.0.0.1:8000/api/redoc). Cuando inicias sesión o te registras, la app te lleva directo al dashboard (o te devuelve al torneo que estabas viendo antes de loguearte). Si quieres ver rápido si el backend responde, entra a `GET /api/health`. En local, la variable `LOCAL_DB` crea y usa el archivo SQLite `.bracketmaker.sqlite3`.

Dentro de **Crear torneo**, solo pon cuántos jugadores son y dale a **Generar nombres** si quieres rellenar rápido con `Jugador 1`, `Jugador 2`, etc., o pega tu propia lista poniendo un nombre por línea. Arriba tienes un botón de **Claro / Oscuro** que detecta el tema de tu compu la primera vez y luego recuerda tu elección. Si lo abres desde el teléfono, aparecen unos botones por ronda para moverte cómodo por la llave.

### Cuentas e inscripción abierta

Para no complicar el registro pidiendo correos ni configurando servidores SMTP, el sistema usa un nombre de usuario (entre 3 y 24 letras minúsculas, sin tildes, números ni guiones bajos) y una contraseña de mínimo 8 caracteres. Por detrás, FastAPI genera un alias interno ya confirmado en Supabase Auth y te inicia sesión en el acto. Para que esto funcione debes tener configuradas `SUPABASE_URL`, `SUPABASE_KEY` y `SUPABASE_SECRET_KEY` en el servidor, incluso si guardas los torneos en SQLite. Las cuentas viejas creadas con correos reales no se migran solas a este formato ([documentación de alta en Supabase](https://supabase.com/docs/reference/javascript/auth-admin-createuser)).

1. Inicia sesión, entra a **Crear torneo**, marca **Inscripción pública**, define el límite de cupos y dale a **Publicar torneo**.
2. Pasa el link a los demás; cada quien entra con su cuenta y ocupa un lugar con su nombre de usuario al darle a **Inscribirme** (y puede salirse mientras siga abierto).
3. En cuanto haya al menos tres inscritos, como organizador puedes darle a **Iniciar torneo** aunque no se hayan llenado todos los cupos. Ahí se cierra el registro y se sortea la llave de una vez.

En la vista de **Perfil** cada usuario puede cambiar su nombre único o subir, cambiar y borrar su foto. FastAPI convierte la imagen a una miniatura ligera en WebP y la guarda en el bucket privado `bracketmaker-avatars` de Supabase Storage (acepta JPG, PNG o WebP de hasta 4 MB). Las llaves ya creadas mantienen el nombre con el que te inscribiste, pero muestran siempre tu foto actualizada.

Solo quien creó el torneo puede arrancarlo, anotar o corregir ganadores y lanzar la sincronización manual con Jira; cualquier otra persona puede entrar a ver cómo va la llave. Si tienes torneos viejos creados antes de meter el sistema de cuentas, puedes tomar el UUID del organizador en **Authentication → Users** de Supabase, pegarlo en `LEGACY_TOURNAMENT_OWNER_ID` y reiniciar FastAPI para tomar el control.

Recuerda dejar las dos terminales abiertas mientras lo usas (y reiniciar Uvicorn cada vez que toques el `.env`).

Si quieres correr las pruebas automáticas y generar el build de producción del frontend:

```powershell
.\.venv\Scripts\python -m unittest discover -s tests -v
npm --prefix frontend run build

```

### Conectar Supabase

1. Copia el contenido de [supabase_schema.sql](https://www.google.com/search?q=supabase_schema.sql) y córrelo en el SQL Editor de tu proyecto en Supabase.
2. En tu `.env`, pon tu `SUPABASE_URL` y una clave de servidor en `SUPABASE_SECRET_KEY` (sirve tanto la nueva secret key como la clásica `service_role`), dejando en `SUPABASE_KEY` la clave publicable. Todas las tablas y funciones RPC quedan protegidas para que solo el servidor pueda tocarlas.
3. Cambia `STORAGE_MODE=supabase` y reinicia FastAPI. A partir de ahí todo lo que crees se guarda en la nube (los datos viejos de SQLite no se pasan solos).

El backend habla con Supabase mediante PostgREST y usa la función `save_managed_bracket` para guardar cupos, inscripciones y partidos en una sola transacción atomizada. Además, si la llave es enorme y PostgREST pagina los resultados, FastAPI se encarga de juntar todas las páginas y validar la revisión para que no se crucen escrituras ([guía de RLS en Supabase](https://supabase.com/docs/guides/database/postgres/row-level-security)). Si ya habías corrido una versión vieja del SQL, vuelve a ejecutar el script actual; está preparado para conservar tus datos y añadir las columnas de propietarios y cupos sin borrar nada.

### Conectar Jira

Para activar Jira, llena `JIRA_URL`, `JIRA_EMAIL`, `JIRA_PROJECT_KEY`, `JIRA_API_TOKEN` y `JIRA_WRITE_KEY` en el backend. Esta última es una llave de seguridad extra inventada para Bracketmaker (la generas rápido con `python -c "import secrets; print(secrets.token_urlsafe(32))"`). Cuando vas a sincronizar desde la web, la escribes en el formulario, el navegador la manda en la cabecera `X-Jira-Write-Key` y borra el campo al terminar; el token real de Atlassian nunca sale de FastAPI.

La cuenta de Jira que uses necesita permisos para crear issues (por defecto crea tareas de tipo `Task` con las prioridades que dicen las skills, aunque puedes ajustarlo en `JIRA_ISSUE_TYPE`). La conexión usa Basic Auth contra la API REST v3 de Jira Cloud ([docs de autenticación](https://developer.atlassian.com/cloud/jira/platform/basic-auth-for-rest-apis/) · [docs de issues v3](https://developer.atlassian.com/cloud/jira/platform/rest/v3/api-group-issues/)).

Si prendes `JIRA_AUTO_SYNC=true`, FastAPI sincroniza los partidos automáticamente cada vez que creas un torneo o actualizas un ganador. Cuando lo subas a Vercel, también tienes que poner en `JIRA_AUTO_SYNC_OWNER_IDS` una lista JSON con los UUID de los organizadores autorizados (sacados de **Authentication → Users** en Supabase); si la dejas vacía, la automatización queda apagada por seguridad. Para las pruebas y la demo usamos `JIRA_PROJECT_KEY=KAN`.

La sincronización corre justo después de guardar la llave, y si un partido ya tenía ticket en Jira, la cuenta también necesita permiso de edición para actualizarle el ganador. Por cada envío manual la API hace hasta cuatro intentos y marca el partido antes de llamar a Atlassian; si se corta la conexión a mitad de camino, busca el ticket usando la etiqueta única `bm-<uuid-del-torneo>-<id-del-partido>` y deja el estado en `review` o `sending` para evitar crear tickets duplicados.

## Cómo funcionan las Agent Skills

Cada vez que se ejecuta una acción, FastAPI lee y valida en vivo el encabezado YAML de los archivos `SKILL.md` (siguiendo la [especificación de Agent Skills](https://agentskills.io/specification)). Esos metadatos no son decorativos: cambian cómo se comporta el código en tiempo real, mientras que el resto del Markdown y los archivos en `references/` documentan las reglas y casos borde.

| Skill | Cuándo entra en acción | Qué cambia en el comportamiento |
| --- | --- | --- |
| [bracket-architect](https://www.google.com/search?q=.github/skills/bracket-architect/SKILL.md) | Al crear un torneo y en cada llamada al agente | `deduplicate` decide si limpia nombres repetidos o si rechaza la petición; `seeding` controla cómo se arma la siembra inicial, y en las auditorías revisa que la apertura coincida con los jugadores guardados. |
| [jira-sync-coordinator](https://www.google.com/search?q=.github/skills/jira-sync-coordinator/SKILL.md) | En `preview`, `sync` y en la sincronización automática | Define las etiquetas (`label`) y las prioridades según la ronda. Filtra los `BYEs` para no crear basura en Jira y reutiliza la clave del ticket si solo cambió el ganador. |

Todo análisis de una llave es 100% reproducible. En cada respuesta la API te devuelve `applied_skills` con los nombres de las skills que corrieron y `agent_trace` con el detalle de qué regla aplicó cada una. De hecho, el test `test_rules_apply_on_each_request` modifica copias temporales de estos archivos y verifica que si cambias `early-priority` de `Medium` a `Low`, las propuestas de cuartos cambian de prioridad al instante, y si pasas `deduplicate` a `"false"`, la API empieza a rechazar nombres duplicados con HTTP 422.

### Model Context Protocol (MCP)

Monté un servidor MCP usando **Streamable HTTP** con el [SDK oficial de Python](https://github.com/modelcontextprotocol/python-sdk), expuesto en `/api/mcp`. Trae tres herramientas de solo lectura (`simular_llave`, `auditar_llave` y `previsualizar_jira`) que reutilizan exactamente el mismo motor de la API REST: `simular_llave` te deja probar cruces sin guardar nada en la base de datos, mientras que las otras dos leen torneos públicos ya creados (la escritura real en Jira se quedó protegida exclusivamente bajo la API REST con su clave de autorización).

Con FastAPI encendido, puedes correr este script para ver cómo negocia el protocolo, lista las herramientas y ejecuta dos simulaciones reales:

```powershell
.\.venv\Scripts\python scripts/demo_mcp.py [http://127.0.0.1:8000/api/mcp](http://127.0.0.1:8000/api/mcp)

```

Esto es lo que devolvió al correrlo en local negociando la versión `2025-11-25` del protocolo:

```json
[
  {"participants":6,"size":8,"byes":2,"eligible":2,"priorities":["Medium"]},
  {"participants":8,"size":8,"byes":0,"eligible":4,"priorities":["Medium"]}
]

```

## Endpoints y pruebas reales

| Método y ruta | Qué hace |
| --- | --- |
| `GET /api/health` | Muestra si estás usando SQLite o Supabase y si Jira automático está activo. |
| `POST /api/auth/signup`, `/login`, `/session`, `/logout` | Manejo completo de cuentas y sesiones usando cookies HttpOnly. |
| `POST /api/tournaments` | Crea una llave directa para la cuenta que tienes abierta. |
| `POST /api/tournaments/publish` | Publica un torneo abierto con un límite de cupos. |
| `GET /api/tournaments` | Lista los torneos guardados. |
| `GET /api/tournaments/{id}` | Devuelve todo el detalle y los partidos de un torneo (o 404 si no existe). |
| `POST /api/tournaments/{id}/registrations` | Te inscribe en un torneo abierto con tu usuario. |
| `DELETE /api/tournaments/{id}/registrations` | Te saca de la inscripción mientras el torneo no haya empezado. |
| `PATCH /api/auth/profile` | Cambia tu nombre de usuario único. |
| `PUT /api/auth/profile/avatar` / `DELETE /api/auth/profile/avatar` | Sube o borra tu foto de perfil. |
| `POST /api/tournaments/{id}/start` | Cierra las inscripciones y sortea la llave con los que entraron. |
| `PATCH /api/tournaments/{id}/matches/{match_id}/winner` | Anota un ganador y devuelve la llave recalculada. |
| `POST /api/agent/process` | Corre el agente en modo `inspect` (auditar), `preview` (simular tickets) o `sync` (mandar a Jira). |
| `POST /api/mcp` | Endpoint del servidor MCP. |

**Ejemplo 1: Torneo impar de 6 jugadores**

*(En estos ejemplos el sorteo coincidió con el orden de lista, pero en cada creación nueva el orden se baraja).*

```json
{"name":"Copa de seis","participants":["Ana","Bruno","Carla","Diego","Elena","Fabio"]}

```

Lo que responde la API (HTTP 201) para la primera ronda:

```json
{
  "name":"Copa de seis",
  "size":8,
  "byes":2,
  "matches":[
    {"id":"r1-m1","players":["Ana",null],"status":"bye","winner":"Ana"},
    {"id":"r1-m2","players":["Diego","Elena"],"status":"ready","winner":null},
    {"id":"r1-m3","players":["Bruno",null],"status":"bye","winner":"Bruno"},
    {"id":"r1-m4","players":["Carla","Fabio"],"status":"ready","winner":null}
  ]
}

```

Si mandas `{"winner":"Diego"}` al partido `r1-m2`, automáticamente el cruce `r2-m1` se pone en estado `ready` enfrentando a Ana contra Diego.

**Ejemplo 2: Torneo par de 8 jugadores**

```json
{"name":"Copa de ocho","participants":["Ana","Bruno","Carla","Diego","Elena","Fabio","Gabriela","Hugo"]}

```

Extracto de la respuesta (HTTP 201, sin BYEs y con los 4 partidos listos):

```json
{"name":"Copa de ocho","size":8,"byes":0,"matches":[{"id":"r1-m1","players":["Ana","Hugo"],"status":"ready","winner":null}]}

```

**Ejemplo 3: Previsualizar y sincronizar con el Agente**

Mandando el `id` de la Copa de seis en modo `preview`:

```json
{"tournament_id":"5fc9afa5-dc66-4bdc-b5fd-6d499685efa7","action":"preview"}

```

La respuesta trae toda la traza de las skills que se aplicaron y los tickets que se crearían (ignorando los 5 nodos que son BYEs o rondas futuras):

```json
{
  "applied_skills":["bracket-architect","jira-sync-coordinator"],
  "agent_trace":[
    {"skill":"bracket-architect","outcome":{"participants":6,"size":8,"byes":2,"valid_counts":true}},
    {"skill":"jira-sync-coordinator","outcome":{"action":"preview","eligible":2,"skipped":5,"states":{"preview":2}}}
  ],
  "issues":[{"match_id":"r1-m2","summary":"Copa de seis | Cuartos | Diego vs Elena","priority":"Medium","state":"preview","jira_key":null}]
}

```

Si cambias `action` a `sync` y mandas tu `X-Jira-Write-Key`, FastAPI crea los issues reales en Atlassian con formato ADF, prioridad y etiquetas, devolviendo algo así:

```json
{"match_id":"r1-m2","summary":"Copa de seis | Cuartos | Diego vs Elena","priority":"Medium","state":"created","jira_key":"DEMO-17"}

```

Si corres esto sin tener Jira configurado, el agente no se cae; simplemente devuelve las propuestas con estado `unconfigured`.

### Pruebas y evidencias en producción

* **Tests unitarios:** Escribí 15 pruebas automatizadas sobre SQLite temporal que validan llaves de 4, 5, 6, 7, 8, 10 y 16 jugadores (y tamaños hasta 1025), avance de rondas, recarga en vivo de las reglas de los `SKILL.md`, paridad entre REST y MCP, permisos de organizador y sincronización con Jira simulado.
* **Frontend y base de datos:** Probé el build de Vue en Edge (portada, dashboard, vista móvil, inscripciones y árbol de llaves) y ejecuté el script SQL varias veces en PostgreSQL para confirmar que no rompe datos previos, bloquea escrituras con revisiones viejas y mantiene cerrado el acceso al rol `anon`.
* **Despliegue real en Vercel:** El 29 de noviembre de 2026 validé [Bracketmaker en producción](https://final-kodigo.vercel.app/) respondiendo HTTP 200 tanto en la web como en Swagger y leyendo torneos reales desde Supabase.
* **MCP en vivo:** Conecté el cliente oficial de MCP al endpoint público `/api/mcp`, negoció `2025-11-25`, descubrió las tres herramientas y devolvió las simulaciones de 6 jugadores (2 BYEs, 2 tickets) y 8 jugadores (0 BYEs, 4 tickets) con la traza completa de las dos skills.
* **Seguridad y permisos de Jira:** Validé que `/api/health` reportara `jira_auto_sync: true`, confirmé con la API de Atlassian que mi usuario tenía permisos de creación y edición sobre `KAN`, y audité tanto el árbol como el historial de Git para asegurar que `.env` nunca se subió al repo.
* **Casos reales en el tablero `KAN`:** En producción se generaron 4 torneos y 32 tickets en `KAN` sin crear ni un solo issue innecesario para los BYEs. En [un torneo masivo de 70 participantes](https://final-kodigo.vercel.app/torneos/bc2e2f43-5cf0-4667-89e0-0708c48ad561), Jira confirmó `KAN-1` y `KAN-2` con sus etiquetas únicas (`r1-m18` y `r1-m26`). Y en la [Copa Kodigo](https://final-kodigo.vercel.app/torneos/fbc5493a-b510-4d4b-9000-337b4f4cb85d) de 6 jugadores, se crearon `KAN-33` para cuartos (`r1-m4`) y `KAN-34` para la semifinal (`r2-m1`).

#### Prueba de Jira automático en Vercel

El mismo 29 de noviembre de 2026 probé el flujo automático completo con [esta llave de seis jugadores](https://final-kodigo.vercel.app/torneos/e336916d-93bc-451c-ad09-de0cb699c35e). Apenas se creó el torneo, los dos partidos activos de primera ronda ya tenían sus tickets listos en Jira ([KAN-35](https://maurchafu10.atlassian.net/browse/KAN-35) y [KAN-36](https://maurchafu10.atlassian.net/browse/KAN-36)) con sus etiquetas de ronda e identificador, mientras que los dos BYEs quedaron limpios sin ticket:

```json
{
  "size": 8,
  "byes": 2,
  "jira_auto_sync": true,
  "matches": [
    {"id": "r1-m1", "status": "bye", "jira_key": null},
    {"id": "r1-m2", "status": "ready", "jira_key": "KAN-35"},
    {"id": "r1-m3", "status": "bye", "jira_key": null},
    {"id": "r1-m4", "status": "ready", "jira_key": "KAN-36"}
  ]
}

```

## Subirlo a Vercel

1. Importa el repositorio en Vercel dejando la raíz del proyecto tal cual está (monorepo). `vercel.json` ya se encarga de compilar Python y Vite, meter los `SKILL.md` dentro de la función serverless y configurar el fallback para Vue Router.
2. Corre el SQL en Supabase y agrega `STORAGE_MODE=supabase`, `SUPABASE_URL`, `SUPABASE_KEY` y `SUPABASE_SECRET_KEY` en las variables de entorno de Vercel (nunca metas secretos en variables `VITE_*`).
3. Agrega el dominio en `MCP_ALLOWED_HOSTS=["final-kodigo.vercel.app"]` (o activa las variables de sistema de Vercel). Si quieres usar Jira automático en producción, activa `JIRA_AUTO_SYNC=true`, mete los UUID permitidos en `JIRA_AUTO_SYNC_OWNER_IDS` y pon las credenciales de `KAN`.
4. Una vez desplegado, entra a `/api/health`, prueba crear cuenta, publicar un torneo e inscribirte, y corre `scripts/demo_mcp.py` apuntando a tu URL pública `/api/mcp`.

[Documentación de vercel.json](https://vercel.com/docs/project-configuration/vercel-json)

## Cómo trabajé con la IA

Durante todo el desarrollo usé herramientas de IA para acelerar la escritura de código y el armado de vistas, pero siempre bajo mi supervisión directa. Yo definí hasta dónde llegaba el alcance del MVP para no salirme de lo pedido, ajusté la lógica de inscripciones y torneos públicos, y fui contrastando cada pieza con los criterios de la rúbrica. También revisé a mano las partes críticas: que el cálculo de BYEs en llaves impares cuadrara, que las skills realmente cambiaran el comportamiento de la API al editarse, que el servidor MCP respondiera bien y que ninguna credencial de Supabase o Jira quedara expuesta en el repositorio.

## Agradecimientos

Quiero agradecer especialmente al profesor **Ronald Mejía** por su paciencia, su dedicación y la claridad con la que explicó cada tema a profundidad durante todo el curso. Se notó mucho el empeño en cada clase y fue muy valioso poder aplicar todo lo aprendido en este proyecto.

