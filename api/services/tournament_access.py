from fastapi import HTTPException

from api.core.config import settings
from api.models.schemas import Account, BracketResponse, StoredBracket
from api.services.avatars import avatar_url
from api.services.jira_service import automatic_sync_for


def organizer_id(bracket: StoredBracket):
    return bracket.owner_id or settings().legacy_tournament_owner_id


def can_manage(bracket: StoredBracket, account: Account | None) -> bool:
    if account is None:
        return False
    return account.id == organizer_id(bracket)


def require_owner(bracket: StoredBracket, account: Account):
    if not can_manage(bracket, account):
        raise HTTPException(403, "Solo el organizador puede modificar este torneo.")


def public_view(bracket: StoredBracket, account: Account | None) -> BracketResponse:
    data = bracket.model_dump(exclude={"owner_id", "registrations"})
    data["can_manage"] = can_manage(bracket, account)
    data["jira_auto_sync"] = automatic_sync_for(organizer_id(bracket))
    data["registered_name"] = bracket.registrations.get(account.id) if account else None
    data["avatars"] = {name: avatar_url(account_id) for account_id, name in bracket.registrations.items()}
    return BracketResponse.model_validate(data)
