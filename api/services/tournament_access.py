from fastapi import HTTPException

from api.core.config import settings
from api.models.schemas import Account, BracketResponse, StoredBracket
from api.services.avatars import avatar_url


def can_manage(bracket: StoredBracket, account: Account | None) -> bool:
    if account is None:
        return False
    owner = bracket.owner_id or settings().legacy_tournament_owner_id
    return account.id == owner


def require_owner(bracket: StoredBracket, account: Account):
    if not can_manage(bracket, account):
        raise HTTPException(403, "Solo el organizador puede modificar este torneo.")


def public_view(bracket: StoredBracket, account: Account | None) -> BracketResponse:
    data = bracket.model_dump(exclude={"owner_id", "registrations"})
    data["can_manage"] = can_manage(bracket, account)
    data["registered_name"] = bracket.registrations.get(account.id) if account else None
    data["avatars"] = {name: avatar_url(account_id) for account_id, name in bracket.registrations.items()}
    return BracketResponse.model_validate(data)
