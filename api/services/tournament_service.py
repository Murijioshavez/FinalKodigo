from uuid import uuid4

from fastapi import HTTPException

from api.core.database import find_match
from api.models.schemas import StoredBracket, TournamentCreate
from api.services.agent_service import create_bracket
from api.services.bracket_engine import advance_winners, mark_jira_changed
from api.services.tournament_access import require_owner


def create_tournament(db, payload, account):
    bracket = create_bracket(payload)
    bracket.owner_id = account.id
    db.save(bracket)
    return bracket


def publish_tournament(db, payload, account):
    bracket = StoredBracket(id=uuid4(), name=payload.name, owner_id=account.id, capacity=payload.capacity,
                            status="open", participants=[], size=0, byes=0, matches=[])
    db.save(bracket)
    return bracket


def change_registration(db, tournament_id, account, *, withdraw=False):
    for _ in range(5):
        bracket, revision = db.get(tournament_id)
        if bracket.status != "open":
            raise HTTPException(409, "Las inscripciones están cerradas.")
        current_name = bracket.registrations.get(account.id)
        if withdraw:
            if current_name is None:
                return bracket
            del bracket.registrations[account.id]
            bracket.participants.remove(current_name)
        else:
            if current_name is not None:
                return bracket
            if len(bracket.participants) >= bracket.capacity:
                raise HTTPException(409, "El torneo ya alcanzó su cupo máximo.")
            name = account.username
            if any(player.casefold() == name.casefold() for player in bracket.participants):
                raise HTTPException(409, "Ese nombre ya figura en las inscripciones de este torneo.")
            bracket.registrations[account.id] = name
            bracket.participants.append(name)
        if db.save(bracket, revision):
            return bracket
    raise HTTPException(409, "Las inscripciones cambiaron. Intenta nuevamente.")


def start_tournament(db, tournament_id, account):
    for _ in range(5):
        bracket, revision = db.get(tournament_id)
        require_owner(bracket, account)
        if bracket.status == "started":
            return bracket, False
        if len(bracket.participants) < 3:
            raise HTTPException(409, "Se requieren al menos 3 jugadores inscritos para iniciar.")
        drawn = create_bracket(TournamentCreate(name=bracket.name, participants=bracket.participants))
        bracket.status = "started"
        bracket.participants, bracket.size, bracket.byes, bracket.matches = (
            drawn.participants, drawn.size, drawn.byes, drawn.matches,
        )
        if db.save(bracket, revision):
            return bracket, True
    raise HTTPException(409, "Las inscripciones cambiaron. Intenta iniciar nuevamente.")


def set_winner(db, tournament_id, match_id, winner, account):
    bracket, revision = db.get(tournament_id)
    require_owner(bracket, account)
    match = find_match(bracket, match_id)
    if match.status == "completed" and match.winner == winner:
        return bracket
    if match.status not in {"ready", "completed"} or winner not in match.players:
        raise HTTPException(409, "El partido debe estar listo o completado y el ganador debe ser uno de sus jugadores.")
    match.winner, match.status = winner, "completed"
    mark_jira_changed(match)
    advance_winners(bracket.matches)
    if not db.save(bracket, revision):
        raise HTTPException(409, "El torneo cambió. Recarga la llave e intenta nuevamente.")
    return bracket
