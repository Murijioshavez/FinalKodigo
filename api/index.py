from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from api.core.config import settings
from api.mcp_server import mcp
from api.routers import agent, auth, tournaments
from api.services.jira_service import automatic_sync_enabled

mcp_app = mcp.streamable_http_app()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    async with mcp.session_manager.run():
        yield


app = FastAPI(title="Bracketmaker API", version="1.1.0", docs_url="/api/docs",
              description="Torneos de eliminación directa, inscripciones y ejecución trazable de skills. "
                          "Las herramientas de solo lectura también están en /api/mcp mediante Streamable HTTP.",
              lifespan=lifespan,
              redoc_url="/api/redoc", openapi_url="/api/openapi.json",
              swagger_ui_oauth2_redirect_url="/api/docs/oauth2-redirect")
app.add_middleware(CORSMiddleware, allow_origins=settings().cors_origins,
                   allow_credentials=True, allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
                   allow_headers=["Content-Type", "X-Jira-Write-Key", "Mcp-Protocol-Version", "Mcp-Session-Id"])
app.include_router(tournaments.router, prefix="/api")
app.include_router(agent.router, prefix="/api")
app.include_router(auth.router, prefix="/api")


@app.middleware("http")
async def prohibit_caching(request: Request, call_next):
    result = await call_next(request)
    if request.url.path.startswith("/api/"):
        result.headers.setdefault("Cache-Control", "private, no-store")
    return result


@app.exception_handler(RequestValidationError)
async def request_validation_error(_request: Request, failure: RequestValidationError):
    return JSONResponse(status_code=422, content={
        "detail": [{field: error[field] for field in ("loc", "msg", "type")} for error in failure.errors()],
    })


@app.get("/api/health", tags=["Estado"])
def health():
    return {"status": "ok", "storage": settings().storage_mode, "jira_auto_sync": automatic_sync_enabled()}
app.mount("/api", mcp_app, name="mcp-transport")
