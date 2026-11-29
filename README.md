# Bracketmaker

Bracketmaker crea torneos de eliminación directa, registra ganadores y prepara issues de Jira. Una cuenta puede generar una llave con una lista propia o publicar un torneo para que los jugadores se inscriban. El motor sortea la siembra a partir de los participantes reales y calcula las rondas y los BYEs. Se requieren al menos 3 participantes distintos para iniciar.

## Arquitectura

| Capa | Responsabilidad |
| --- | --- |
| Vue 3, Vue Router y Tailwind | Listado, formulario con cantidad editable y generación de nombres, detalle de la llave y panel de skills. Las vistas reutilizan los patrones del export de Stitch y se adaptan a pantallas móviles, tabletas y escritorio. |
| `api/index.py` y `api/routers/` | Entrada ASGI, configuración CORS, contratos REST y documentación interactiva. |
| `api/models/` | Validación y contratos Pydantic para torneos, partidos, resultados y trazas. |
| `api/services/` | Operaciones de torneos, cuentas, motor de llaves, ejecución de skills y adaptador Jira REST v3. |
| `api/core/` | Configuración de Pydantic Settings y adaptadores de SQLite y Supabase. |
| `api/mcp_server.py` | Adaptador del SDK oficial de MCP que expone las mismas operaciones de análisis del agente. |
| `supabase_schema.sql` | Tablas, permisos, RLS y función transaccional de escritura. |

El cliente consume rutas relativas a `/api`. Vite reenvía esas rutas a FastAPI en desarrollo. En Vercel, la función Python atiende `/api` y el compilado de Vue atiende las rutas de la SPA.

La migración de Stitch se puede comparar con el [formulario original](stitch_bracketmaker_tournament_dashboard/bracketmaker_create_tournament/code.html) y la [vista original de la llave](stitch_bracketmaker_tournament_dashboard/bracketmaker_bracket_view/code.html). En Vue, `TournamentCreate.vue` reemplaza el formulario estático, `BracketTree.vue` conecta los partidos y `TournamentDetail.vue` incorpora los BYEs, el avance de ganadores y el panel del agente.

### Cómo se construye la llave

Tras normalizar nombres y eliminar duplicados, se sortea el orden de siembra y se guarda en `participants`. Para N participantes, P es la menor potencia de dos mayor o igual que N. La llave contiene P − 1 nodos y P − N pases directos en la primera ronda. Para ocho plazas, el orden reflejado de semillas es `1, 8, 4, 5, 2, 7, 3, 6`. Cada BYE tiene ganador automático. Un partido posterior pasa de `pending` a `ready` cuando dispone de ambos ganadores de origen. La interfaz destaca cada victoria registrada y muestra el nombre del campeón a la derecha de la final.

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

Cada escritura posterior comprueba la revisión del torneo. Para corregir un resultado, selecciona al otro jugador en la tarjeta del partido. Bracketmaker recalcula los enfrentamientos posteriores y borra los resultados de aquellos cuyos participantes cambiaron. Las rondas vuelven a habilitarse cuando conocen a ambos jugadores. Volver a enviar el mismo ganador es idempotente.

## Ejecutar en local

Requisitos de referencia: Python 3.12, Node.js 22 o superior y npm. Ejecuta estos comandos desde la raíz. Si ya existe `.env`, conserva sus valores.

```powershell
if (!(Test-Path .env)) { Copy-Item .env.example .env }
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python -m uvicorn api.index:app --reload
```

En una segunda terminal:

```powershell
npm --prefix frontend ci
npm --prefix frontend run dev
```

Abre [la portada local](http://localhost:5173), [el dashboard de torneos](http://localhost:5173/torneos), [Swagger](http://127.0.0.1:8000/api/docs) o [ReDoc](http://127.0.0.1:8000/api/redoc). Al registrarte o iniciar sesión, el dashboard es el destino por defecto. Si abriste un torneo antes de identificarte, Bracketmaker te devuelve a ese torneo. Para comprobar el estado, consulta `GET /api/health`. En modo local, `LOCAL_DB` define el archivo SQLite e inicia con `.bracketmaker.sqlite3`.

En **Crear torneo**, indica la cantidad y usa **Generar nombres** para rellenar la lista con `Jugador 1`, `Jugador 2` y los siguientes. Puedes sustituirlos o pegar tu propia lista con un nombre por línea. El selector **Claro / Oscuro** usa la preferencia del sistema en la primera visita y conserva la elección en el navegador. En pantallas pequeñas, usa los botones de ronda para desplazarte por la llave.

### Cuentas e inscripción pública

La autenticación usa un nombre de usuario de 3 a 24 letras sin tildes, números o guiones bajos, y una contraseña de al menos 8 caracteres. Los nombres de usuario se guardan en minúsculas. FastAPI crea la cuenta con un alias interno confirmado en Supabase Auth y abre la sesión en el mismo formulario. El alta no pide correo ni usa SMTP. Configura `SUPABASE_URL`, `SUPABASE_KEY` y `SUPABASE_SECRET_KEY` en el servidor, incluso si guardas los torneos en SQLite. Las cuentas previas registradas con un correo real no se convierten automáticamente en usuarios de este flujo. [Alta de usuarios desde servidor](https://supabase.com/docs/reference/javascript/auth-admin-createuser)

1. Inicia sesión y elige **Inscripción pública** en **Crear torneo**. Indica el cupo y pulsa **Publicar torneo**.
2. Comparte el enlace. Cada cuenta ocupa una plaza con su nombre de usuario al pulsar **Inscribirme**. Puede revocar su inscripción mientras el torneo esté abierto.
3. Cuando haya por lo menos tres jugadores, el organizador puede pulsar **Iniciar torneo**, aunque queden vacantes. La operación cierra el registro y genera la llave en una sola revisión.

En **Perfil**, cada cuenta puede cambiar su nombre de usuario único y subir, reemplazar o retirar su foto. El nombre nuevo se usa para iniciar sesión y para próximas inscripciones. Las llaves conservan los nombres inscritos y muestran la foto actual de la cuenta vinculada. FastAPI convierte las fotos a miniaturas WebP y usa el bucket privado `bracketmaker-avatars` de Supabase Storage. La API solo acepta una foto JPG, PNG o WebP de hasta 4 MB y sirve las miniaturas para el perfil y las llaves.

Solo el organizador puede iniciar el torneo, registrar o corregir ganadores y usar la sincronización manual con Jira. El público puede consultar la llave. Los torneos anteriores se conservan. Para administrar los que se crearon antes de las cuentas, asigna el UUID del organizador que aparece en **Authentication → Users** a `LEGACY_TOURNAMENT_OWNER_ID` y reinicia FastAPI.

Deja ambas terminales abiertas. Si la interfaz indica que FastAPI no está disponible en el puerto 8000, inicia Uvicorn desde la raíz y comprueba que `/api/health` responde antes de recargar la página. Reinicia Uvicorn después de editar `.env`.

Para ejecutar la suite y compilar la SPA:

```powershell
.\.venv\Scripts\python -m unittest discover -s tests -v
npm --prefix frontend run build
```

### Activar Supabase

1. Ejecuta [supabase_schema.sql](supabase_schema.sql) en el SQL Editor del proyecto.
2. Guarda `SUPABASE_URL` y una clave de servidor en `SUPABASE_SECRET_KEY`. Admite una clave secreta de Supabase o la clave heredada `service_role`. La variable `SUPABASE_KEY` conserva la clave publicable para la configuración del proyecto. Las tablas y la RPC están reservadas al servidor.
3. Cambia `STORAGE_MODE=supabase` y reinicia FastAPI. Crea un torneo nuevo y comprueba que aparece tras reiniciar. Los torneos existentes en SQLite requieren una migración de datos independiente.

El adaptador usa PostgREST. `save_managed_bracket` guarda el cupo, el registro y la llave en una transacción. Sin el esquema o la configuración de servidor, la API devuelve HTTP 503. [RLS en Supabase](https://supabase.com/docs/guides/database/postgres/row-level-security)

Si ya ejecutaste un esquema anterior, vuelve a ejecutar el archivo actualizado antes de crear o publicar torneos con cuentas. El script conserva los datos e incorpora el propietario, el cupo y las inscripciones. El backend pagina los partidos cuando PostgREST recorta una llave grande y comprueba la revisión para evitar mezclar resultados de distintas escrituras.

### Activar Jira

Configura `JIRA_URL`, `JIRA_EMAIL`, `JIRA_PROJECT_KEY`, `JIRA_API_TOKEN` y `JIRA_WRITE_KEY` en el backend. La última es una clave privada propia de Bracketmaker. Puedes generarla con `python -c "import secrets; print(secrets.token_urlsafe(32))"` y guardarla localmente. El operador la introduce en el panel, que la transmite como `X-Jira-Write-Key` y limpia el campo tras ejecutar la acción. El token de Atlassian se usa únicamente desde FastAPI.

Si el panel indica que la clave de Bracketmaker es incorrecta, copia el valor de `JIRA_WRITE_KEY` en el campo **Clave de Bracketmaker**. Tras actualizar cualquiera de los valores de Jira en `.env`, reinicia FastAPI.

La cuenta necesita permiso para crear issues. Por defecto se solicita el tipo `Task` y las prioridades declaradas en la skill. Si el proyecto usa otros nombres, cambia `JIRA_ISSUE_TYPE` y los metadatos de la skill. La integración utiliza autenticación básica para el endpoint del sitio Jira Cloud con tokens compatibles con esa URL. [Autenticación de Jira](https://developer.atlassian.com/cloud/jira/platform/basic-auth-for-rest-apis/) · [REST v3 de issues](https://developer.atlassian.com/cloud/jira/platform/rest/v3/api-group-issues/)

Activa `JIRA_AUTO_SYNC=true` para sincronizar desde FastAPI al crear torneos o registrar y corregir resultados. En Vercel, configura también `JIRA_AUTO_SYNC_OWNER_IDS` con un arreglo JSON de UUID autorizados, obtenidos en **Supabase → Authentication → Users**. Una lista vacía desactiva la automatización en Vercel. La API y la vista de detalle informan si el torneo está habilitado para sincronización automática. Usa `JIRA_PROJECT_KEY=KAN` para la demostración.

La sincronización automática se ejecuta después de guardar la llave. Si un partido ya tiene un issue, la cuenta también necesita permiso de edición para actualizar su enfrentamiento o ganador. El formulario manual permite reintentar envíos desde la cuenta propietaria. Los torneos existentes se revisan cuando se registre su siguiente resultado. Las tareas en segundo plano están sujetas a la duración de la función de Vercel.

Cada solicitud manual intenta hasta cuatro envíos. La API reserva cada partido antes de llamar a Jira y guarda la clave creada. Ante un rechazo explícito se puede corregir la configuración y reintentar. Ante una creación incierta o una interrupción durante el envío, busca el issue por la etiqueta única `bm-<uuid-del-torneo>-<id-del-partido>`. El MVP conserva los estados `review` o `sending` para evitar crear un duplicado. La reconciliación de esos estados es manual.

## Agent Skills

FastAPI lee y valida el frontmatter YAML de los archivos `SKILL.md` al ejecutarlos. Los metadatos declaran reglas que el código interpreta en tiempo de ejecución. El cuerpo Markdown y los archivos de `references/` documentan el procedimiento, los casos esperados y la recuperación de envíos inciertos. [Especificación de Agent Skills](https://agentskills.io/specification)

| Skill | Cuándo se ejecuta | Regla observable |
| --- | --- | --- |
| [bracket-architect](.github/skills/bracket-architect/SKILL.md) | Creación del torneo y cada acción del agente | `deduplicate` controla si se conservan los primeros nombres normalizados o se rechazan duplicados. `seeding` controla la siembra para torneos nuevos. La auditoría compara la apertura con el orden de siembra guardado. |
| [jira-sync-coordinator](.github/skills/jira-sync-coordinator/SKILL.md) | `preview`, `sync` y sincronización automática | `label` y las prioridades por fase cambian los campos emitidos. La sincronización crea issues para enfrentamientos activos y reutiliza sus claves si cambia un resultado. |

El análisis de una llave guardada es reproducible con sus jugadores, su siembra y los metadatos vigentes. `applied_skills` enumera las skills ejecutadas y `agent_trace` contiene sus reglas y resultados. La prueba `test_rules_apply_on_each_request` usa copias temporales de los archivos y comprueba dos efectos. Cambiar `early-priority` de `Medium` a `Low` modifica la prioridad de las propuestas de cuartos. Cambiar `deduplicate` de `"true"` a `"false"` hace que los nombres repetidos se rechacen con HTTP 422.

### Model Context Protocol

El servidor MCP usa **Streamable HTTP** y el SDK oficial. El endpoint local es `http://127.0.0.1:8000/api/mcp`. Las herramientas `simular_llave`, `auditar_llave` y `previsualizar_jira` usan la misma lógica que la API REST. Simular no guarda torneos. Auditar y previsualizar operan sobre un torneo público existente. La escritura en Jira se realiza desde la aplicación mediante su API REST, con las autorizaciones descritas arriba. [SDK oficial de MCP](https://github.com/modelcontextprotocol/python-sdk)

Con FastAPI en ejecución, prueba el handshake, el listado de herramientas y dos llamadas reales al protocolo:

```powershell
.\.venv\Scripts\python scripts/demo_mcp.py http://127.0.0.1:8000/api/mcp
```

Extracto de la ejecución local verificada con el cliente oficial. El servidor negoció el protocolo `2025-11-25` y anunció las tres herramientas:

```json
[
  {"participants":6,"size":8,"byes":2,"eligible":2,"priorities":["Medium"]},
  {"participants":8,"size":8,"byes":0,"eligible":4,"priorities":["Medium"]}
]
```

## API y evidencia reproducible

| Método y ruta | Resultado |
| --- | --- |
| `GET /api/health` | Modo de almacenamiento activo. |
| `POST /api/auth/signup`, `/login`, `/session`, `/logout` | Registro, inicio, recuperación y cierre de sesión mediante cookies HttpOnly. |
| `POST /api/tournaments` | Genera una llave directa para la cuenta autenticada. |
| `POST /api/tournaments/publish` | Publica un torneo abierto con cupo máximo. |
| `GET /api/tournaments` | Torneos registrados. |
| `GET /api/tournaments/{id}` | Llave persistida o HTTP 404. |
| `POST /api/tournaments/{id}/registrations` | Inscribe con el usuario autenticado mientras haya plazas. |
| `DELETE /api/tournaments/{id}/registrations` | Revoca la inscripción propia mientras siga abierta. |
| `PATCH /api/auth/profile` | Actualiza el nombre de usuario único de la cuenta autenticada. |
| `PUT /api/auth/profile/avatar` / `DELETE /api/auth/profile/avatar` | Guarda o retira la foto de perfil. |
| `POST /api/tournaments/{id}/start` | Cierra el registro y sortea la llave con los inscritos. |
| `PATCH /api/tournaments/{id}/matches/{match_id}/winner` | Registra un ganador y devuelve la llave actualizada. |
| `POST /api/agent/process` | `inspect` audita, `preview` propone y `sync` envía a Jira si está configurado. |
| `POST /api/mcp` | Handshake MCP y llamadas a herramientas de solo lectura. |

**Crear con seis participantes**

Los ejemplos muestran un sorteo que coincidió con el orden de inscripción. En cada creación los emparejamientos y los BYEs se asignan a partir del nuevo sorteo.

```json
{"name":"Copa de seis","participants":["Ana","Bruno","Carla","Diego","Elena","Fabio"]}
```

Extracto del HTTP 201 para la primera ronda:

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

Pasa `{"winner":"Diego"}` a la ruta de ganadores de `r1-m2`. El nodo `r2-m1` queda listo con Ana y Diego.

**Crear con ocho participantes**

```json
{"name":"Copa de ocho","participants":["Ana","Bruno","Carla","Diego","Elena","Fabio","Gabriela","Hugo"]}
```

Extracto del HTTP 201:

```json
{"name":"Copa de ocho","size":8,"byes":0,"matches":[{"id":"r1-m1","players":["Ana","Hugo"],"status":"ready","winner":null}]}
```

**Previsualizar y sincronizar**

Sustituye el UUID ilustrativo por el `id` devuelto al crear la Copa de seis y ejecuta la vista previa antes de registrar ganadores.

```json
{"tournament_id":"5fc9afa5-dc66-4bdc-b5fd-6d499685efa7","action":"preview"}
```

Extracto de la respuesta:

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

Con Jira habilitado, cambia la acción a `sync` y envía el encabezado `X-Jira-Write-Key`. Jira recibe un issue con asunto, descripción ADF, prioridad y etiquetas. Un resultado exitoso individual tiene esta forma ilustrativa:

```json
{"match_id":"r1-m2","summary":"Copa de seis | Cuartos | Diego vs Elena","priority":"Medium","state":"created","jira_key":"DEMO-17"}
```

Puedes simular una llave con MCP sin credenciales de Jira ni Supabase. Los torneos reales requieren una cuenta. Si faltan credenciales para escribir en Jira, el agente devuelve propuestas con estado `unconfigured`. Swagger muestra los modelos completos.

### Comprobaciones realizadas

- 15 pruebas de la API con SQLite temporal. Cubren llaves de 4, 5, 6, 7, 8, 10 y 16 jugadores, tamaños hasta 1025, avance, relectura de reglas, paridad entre REST y MCP, permisos del organizador y sincronización automática con Jira simulado.
- Compilación de Vue y pruebas en Edge de la portada, el dashboard, los formularios móviles, la inscripción y la visualización de la llave.
- Aplicación repetida del SQL en PostgreSQL embebido. Se comprobó que la escritura inicial funciona, una revisión obsoleta se rechaza y el rol anónimo carece de acceso.
- Validación del frontmatter de ambas skills. El despliegue auditado de [Bracketmaker](https://final-kodigo.vercel.app/) devolvió HTTP 200 para el dashboard, Swagger y la consulta de torneos en Supabase. Una vista previa pública devolvió las dos skills y sus dos trazas. La verificación del MCP publicado y una escritura real de demostración en `KAN` corresponden al siguiente despliegue.
- Jira devolvió HTTP 200 para los permisos de creación y edición en `KAN` y confirmó que el tipo de issue configurado está disponible. La revisión del árbol y el historial de Git comprobó que `.env` está excluido. La prueba automatizada de Jira sustituyó el transporte HTTP.

## Desplegar en Vercel

1. Importa el repositorio y deja la raíz del proyecto en la raíz del monorepo. `vercel.json` define los builders de Python y Vite, incluye los `SKILL.md` en el empaquetado de la función y aplica el fallback de Vue Router.
2. Aplica el SQL y configura `STORAGE_MODE=supabase`, `SUPABASE_URL`, `SUPABASE_KEY` y `SUPABASE_SECRET_KEY`. Si se habilita Jira, añade sus variables en el panel de Vercel. Mantén las credenciales fuera del repositorio y de las variables `VITE_*`.
3. Expón las variables de sistema de Vercel o añade `MCP_ALLOWED_HOSTS=["final-kodigo.vercel.app"]` con el dominio real. Si vas a demostrar Jira automático, configura `JIRA_AUTO_SYNC=true`, su lista de organizadores y las credenciales de `KAN` en **Production**.
4. Después del despliegue verifica `/api/health`, el registro, la publicación y la inscripción. Ejecuta `scripts/demo_mcp.py` con la URL pública terminada en `/api/mcp`. Para Jira, crea un torneo de seis jugadores con un organizador habilitado y comprueba que las dos primeras propuestas se guardan con claves `KAN-…` y que cada BYE queda excluido.

[Configuración de proyectos de Vercel](https://vercel.com/docs/project-configuration/vercel-json)

## Metodología y uso de IA

La IA se utilizó como herramienta de aceleración y soporte bajo supervisión humana. El responsable del proyecto estableció el alcance del MVP, corrigió los flujos de inscripción y publicación y contrastó la implementación con la rúbrica. Las comprobaciones del código incluyen los casos de BYEs, la relectura de skills, el protocolo MCP y el control de acceso a Jira. El tablero y las credenciales de producción se gestionan por separado del repositorio.

## Agradecimientos

Gracias al profesor Ronald Mejía por su paciencia, su dedicación y la claridad con la que explicó a fondo cada tema del curso. Fue muy valioso aprender en sus clases y aplicar ese conocimiento a este proyecto.
