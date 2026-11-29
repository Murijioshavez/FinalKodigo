from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends

from api.core.auth import optional_account, require_account, same_origin
from api.core.database import store
from api.models.schemas import Account, BracketResponse, TournamentCreate, TournamentPublish, WinnerRequest
from api.services.agent_service import schedule_auto_sync
from api.services.tournament_access import public_view
from api.services.tournament_service import (change_registration, create_tournament, publish_tournament,
                                             set_winner, start_tournament)

router = APIRouter(prefix="/tournaments", tags=["Torneos"])
signed_in = {401: {"description": "Se requiere una sesión."}}
conflict = {**signed_in, 409: {"description": "El estado del torneo impide la operación o cambió durante la solicitud."}}
owner_only = {**conflict, 403: {"description": "Solo el organizador puede realizar esta acción."}}


@router.post("", response_model=BracketResponse, status_code=201, dependencies=[Depends(same_origin)],
             responses=signed_in, summary="Crear y sortear una llave")
def create(payload: TournamentCreate, tasks: BackgroundTasks, account: Account = Depends(require_account)):
    """Crea un torneo ya iniciado y asigna los BYEs en función de los jugadores distintos."""
    db = store()
    bracket = create_tournament(db, payload, account)
    schedule_auto_sync(tasks, db, bracket)
    return public_view(bracket, account)


@router.post("/publish", response_model=BracketResponse, status_code=201, dependencies=[Depends(same_origin)],
             responses=signed_in, summary="Publicar inscripciones")
def publish(payload: TournamentPublish, account: Account = Depends(require_account)):
    return public_view(publish_tournament(store(), payload, account), account)


@router.get("", response_model=list[BracketResponse], summary="Listar torneos públicos")
def list_tournaments():
    return [public_view(bracket, None) for bracket in store().list()]


@router.get("/{tournament_id}", response_model=BracketResponse, summary="Consultar un torneo o su llave",
            responses={404: {"description": "No se encontró el torneo."}})
def detail(tournament_id: UUID, account: Account | None = Depends(optional_account)):
    bracket, _ = store().get(tournament_id)
    return public_view(bracket, account)


@router.post("/{tournament_id}/registrations", response_model=BracketResponse, dependencies=[Depends(same_origin)],
             responses=conflict, summary="Inscribir al usuario autenticado")
def register(tournament_id: UUID, account: Account = Depends(require_account)):
    return public_view(change_registration(store(), tournament_id, account), account)


@router.delete("/{tournament_id}/registrations", response_model=BracketResponse, dependencies=[Depends(same_origin)],
               responses=conflict, summary="Retirar la inscripción propia")
def unregister(tournament_id: UUID, account: Account = Depends(require_account)):
    return public_view(change_registration(store(), tournament_id, account, withdraw=True), account)


@router.post("/{tournament_id}/start", response_model=BracketResponse, dependencies=[Depends(same_origin)],
             responses=owner_only, summary="Cerrar el registro y generar la llave")
def start(tournament_id: UUID, tasks: BackgroundTasks, account: Account = Depends(require_account)):
    """Sortea la llave con tres o más inscritos, aunque queden vacantes."""
    db = store()
    bracket, started_now = start_tournament(db, tournament_id, account)
    if started_now:
        schedule_auto_sync(tasks, db, bracket)
    return public_view(bracket, account)


@router.patch("/{tournament_id}/matches/{match_id}/winner", response_model=BracketResponse,
              dependencies=[Depends(same_origin)], responses=owner_only, summary="Registrar o corregir un ganador")
def record_winner(tournament_id: UUID, match_id: str, payload: WinnerRequest, tasks: BackgroundTasks,
                  account: Account = Depends(require_account)):
    """Propaga el ganador y reabre los partidos que cambien tras una corrección."""
    db = store()
    bracket = set_winner(db, tournament_id, match_id, payload.winner, account)
    schedule_auto_sync(tasks, db, bracket, match_id)
    return public_view(bracket, account)
