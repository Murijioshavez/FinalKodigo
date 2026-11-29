from uuid import UUID, uuid4

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException

from api.core.auth import optional_account, require_account, same_origin
from api.core.database import find_match, store
from api.models.schemas import (Account, BracketResponse, StoredBracket,
                                TournamentCreate, TournamentPublish, WinnerRequest)
from api.services.agent_service import create_bracket, schedule_auto_sync
from api.services.bracket_engine import advance_winners, mark_jira_changed
from api.services.tournament_access import public_view, require_owner

router = APIRouter(prefix="/tournaments", tags=["Torneos"])


@router.post("", response_model=BracketResponse, status_code=201, dependencies=[Depends(same_origin)])
def create(payload: TournamentCreate, tasks: BackgroundTasks, account: Account = Depends(require_account)):
    bracket = create_bracket(payload)
    bracket.owner_id = account.id
    db = store()
    db.save(bracket)
    schedule_auto_sync(tasks, db, bracket)
    return public_view(bracket, account)


@router.post("/publish", response_model=BracketResponse, status_code=201, dependencies=[Depends(same_origin)])
def publish(payload: TournamentPublish, account: Account = Depends(require_account)):
    bracket = StoredBracket(id=uuid4(), name=payload.name, owner_id=account.id, capacity=payload.capacity,
                            status="open", participants=[], size=0, byes=0, matches=[])
    store().save(bracket)
    return public_view(bracket, account)


@router.get("", response_model=list[BracketResponse])
def list_tournaments():
    return [public_view(bracket, None) for bracket in store().list()]


@router.get("/{tournament_id}", response_model=BracketResponse)
def detail(tournament_id: UUID, account: Account | None = Depends(optional_account)):
    bracket, _ = store().get(tournament_id)
    return public_view(bracket, account)


@router.post("/{tournament_id}/registrations", response_model=BracketResponse, dependencies=[Depends(same_origin)])
def register(tournament_id: UUID, account: Account = Depends(require_account)):
    db = store()
    name = account.username
    for _ in range(5):
        bracket, revision = db.get(tournament_id)
        if bracket.status != "open":
            raise HTTPException(409, "Las inscripciones están cerradas.")
        if account.id in bracket.registrations:
            return public_view(bracket, account)
        if len(bracket.participants) >= bracket.capacity:
            raise HTTPException(409, "El torneo ya alcanzó su cupo máximo.")
        if any(player.casefold() == name.casefold() for player in bracket.participants):
            raise HTTPException(409, "Ese nombre ya figura en las inscripciones de este torneo.")
        bracket.registrations[account.id] = name
        bracket.participants.append(name)
        if db.save(bracket, revision):
            return public_view(bracket, account)
    raise HTTPException(409, "Las inscripciones cambiaron. Intenta nuevamente.")


@router.delete("/{tournament_id}/registrations", response_model=BracketResponse, dependencies=[Depends(same_origin)])
def unregister(tournament_id: UUID, account: Account = Depends(require_account)):
    db = store()
    for _ in range(5):
        bracket, revision = db.get(tournament_id)
        if bracket.status != "open":
            raise HTTPException(409, "Solo puedes retirar tu inscripción mientras el torneo esté abierto.")
        name = bracket.registrations.pop(account.id, None)
        if name is None:
            return public_view(bracket, account)
        bracket.participants.remove(name)
        if db.save(bracket, revision):
            return public_view(bracket, account)
    raise HTTPException(409, "Las inscripciones cambiaron. Intenta nuevamente.")


@router.post("/{tournament_id}/start", response_model=BracketResponse, dependencies=[Depends(same_origin)])
def start(tournament_id: UUID, tasks: BackgroundTasks, account: Account = Depends(require_account)):
    db = store()
    for _ in range(5):
        bracket, revision = db.get(tournament_id)
        require_owner(bracket, account)
        if bracket.status == "started":
            return public_view(bracket, account)
        if len(bracket.participants) < 3:
            raise HTTPException(409, "Se requieren al menos 3 jugadores inscritos para iniciar.")
        drawn = create_bracket(TournamentCreate(name=bracket.name, participants=bracket.participants))
        bracket.status = "started"
        bracket.participants, bracket.size, bracket.byes, bracket.matches = (
            drawn.participants, drawn.size, drawn.byes, drawn.matches,
        )
        if db.save(bracket, revision):
            schedule_auto_sync(tasks, db, bracket)
            return public_view(bracket, account)
    raise HTTPException(409, "Las inscripciones cambiaron. Intenta iniciar nuevamente.")


@router.patch("/{tournament_id}/matches/{match_id}/winner", response_model=BracketResponse,
              dependencies=[Depends(same_origin)])
def record_winner(tournament_id: UUID, match_id: str, payload: WinnerRequest, tasks: BackgroundTasks,
                  account: Account = Depends(require_account)):
    db = store()
    bracket, revision = db.get(tournament_id)
    require_owner(bracket, account)
    match = find_match(bracket, match_id)
    if match.status == "completed" and match.winner == payload.winner:
        schedule_auto_sync(tasks, db, bracket, match.id)
        return public_view(bracket, account)
    if match.status not in {"ready", "completed"} or payload.winner not in match.players:
        raise HTTPException(409, "El partido debe estar listo o completado y el ganador debe ser uno de sus jugadores.")
    match.winner, match.status = payload.winner, "completed"
    mark_jira_changed(match)
    advance_winners(bracket.matches)
    if not db.save(bracket, revision):
        raise HTTPException(409, "El torneo cambió. Recarga la llave e intenta nuevamente.")
    schedule_auto_sync(tasks, db, bracket, match.id)
    return public_view(bracket, account)
