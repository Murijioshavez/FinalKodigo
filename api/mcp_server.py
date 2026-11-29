from os import getenv
from uuid import UUID

from fastapi import HTTPException
from mcp.server.fastmcp import FastMCP
from mcp.server.fastmcp.exceptions import ToolError
from mcp.server.transport_security import TransportSecuritySettings
from mcp.types import ToolAnnotations
from pydantic import ValidationError
from starlette.concurrency import run_in_threadpool

from api.core.config import settings
from api.core.database import store
from api.models.schemas import AgentRequest, AgentResponse, TournamentCreate
from api.services.agent_service import create_bracket, process_agent


def transport_security():
    public_hosts = set(settings().mcp_allowed_hosts)
    public_hosts.update(host for name in ("VERCEL_URL", "VERCEL_PROJECT_PRODUCTION_URL")
                        if (host := getenv(name)))
    return TransportSecuritySettings(
        enable_dns_rebinding_protection=True,
        allowed_hosts=["localhost", "localhost:*", "127.0.0.1", "127.0.0.1:*", "[::1]", "[::1]:*",
                       *sorted(public_hosts)],
        allowed_origins=[*settings().cors_origins, *(f"https://{host}" for host in sorted(public_hosts))],
    )


mcp = FastMCP("Bracketmaker", stateless_http=True, json_response=True,
              transport_security=transport_security(),
              instructions="Simula y audita llaves y consulta propuestas para Jira. Las herramientas son de solo lectura.")
read_only = ToolAnnotations(readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=False)


def analyze_existing(tournament_id: UUID, action: str) -> AgentResponse:
    try:
        db = store()
        bracket, _ = db.get(tournament_id)
        return process_agent(db, AgentRequest(tournament_id=tournament_id, action=action), None, bracket)
    except HTTPException as error:
        raise ToolError(str(error.detail)) from None


@mcp.tool(annotations=read_only)
async def auditar_llave(tournament_id: UUID) -> AgentResponse:
    """Comprueba la siembra guardada, el total de enfrentamientos y los BYEs de un torneo existente."""
    return await run_in_threadpool(analyze_existing, tournament_id, "inspect")


@mcp.tool(annotations=read_only)
async def previsualizar_jira(tournament_id: UUID) -> AgentResponse:
    """Devuelve los partidos elegibles, las etiquetas y las prioridades sin llamar a Jira."""
    return await run_in_threadpool(analyze_existing, tournament_id, "preview")


@mcp.tool(annotations=ToolAnnotations(readOnlyHint=True, destructiveHint=False, openWorldHint=False))
def simular_llave(name: str, participants: list[str]) -> AgentResponse:
    """Sortea una llave de prueba con las skills activas sin guardar un torneo ni enviar issues."""
    try:
        bracket = create_bracket(TournamentCreate(name=name, participants=participants))
        return process_agent(None, AgentRequest(tournament_id=bracket.id), None, bracket)
    except HTTPException as error:
        raise ToolError(str(error.detail)) from None
    except ValidationError:
        raise ToolError("Indica un título y tres o más nombres de participantes válidos.") from None
