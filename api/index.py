from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from api.core.config import settings
from api.routers import agent, auth, tournaments
from api.services.jira_service import automatic_sync_enabled

app = FastAPI(title="Bracketmaker API", version="1.0.0", docs_url="/api/docs",
              redoc_url="/api/redoc", openapi_url="/api/openapi.json",
              swagger_ui_oauth2_redirect_url="/api/docs/oauth2-redirect")
app.add_middleware(CORSMiddleware, allow_origins=settings().cors_origins,
                   allow_credentials=True, allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
                   allow_headers=["Content-Type", "X-Jira-Write-Key"])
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
