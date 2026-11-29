from fastapi import APIRouter, Depends, Header, HTTPException, Request

from api.core.auth import optional_account, same_origin
from api.core.database import store
from api.models.schemas import Account, AgentRequest, AgentResponse
from api.services.agent_service import process_agent
from api.services.tournament_access import require_owner

router = APIRouter(prefix="/agent", tags=["Agente"])


@router.post("/process", response_model=AgentResponse)
def process(payload: AgentRequest, request: Request, x_jira_write_key: str | None = Header(default=None),
            account: Account | None = Depends(optional_account)):
    db = store()
    bracket, _ = db.get(payload.tournament_id)
    if payload.action == "sync":
        same_origin(request)
        if account is None:
            raise HTTPException(401, "Inicia sesión para continuar.")
        require_owner(bracket, account)
    if bracket.status != "started":
        raise HTTPException(409, "Primero inicia el torneo para generar su llave.")
    return process_agent(db, payload, x_jira_write_key, bracket)
