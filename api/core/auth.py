from urllib.parse import urlsplit

import httpx
from fastapi import Depends, HTTPException, Request, Response
from pydantic import ValidationError

from api.core.config import settings
from api.models.schemas import Account
from api.services.avatars import avatar_url

ACCESS_COOKIE = "bracketmaker_access"
REFRESH_COOKIE = "bracketmaker_refresh"


def same_origin(request: Request):
    origin = request.headers.get("origin")
    if not origin or origin in settings().cors_origins:
        return
    try:
        parsed = urlsplit(origin)
    except ValueError:
        raise HTTPException(403, "La solicitud debe venir desde Bracketmaker.") from None
    if parsed.scheme not in {"http", "https"} or parsed.netloc != request.url.netloc:
        raise HTTPException(403, "La solicitud debe venir desde Bracketmaker.")


def auth_request(method, path, token=None, *, admin=False, **kwargs):
    config = settings()
    key = (config.supabase_secret_key if admin else config.supabase_key).get_secret_value()
    if not config.supabase_url or not key:
        raise HTTPException(503, "Configura Supabase Auth en el servidor.")
    headers = {"apikey": key}
    if admin and not key.startswith("sb_secret_"):
        headers["Authorization"] = f"Bearer {key}"
    if token:
        headers["Authorization"] = f"Bearer {token}"
    try:
        response = httpx.request(method, f"{config.supabase_url.rstrip('/')}/auth/v1/{path}",
                                 headers=headers, timeout=8, **kwargs)
    except httpx.HTTPError:
        raise HTTPException(503, "Supabase Auth no está disponible.") from None
    if response.status_code >= 500:
        raise HTTPException(503, "Supabase Auth no está disponible.")
    if response.status_code == 429:
        raise HTTPException(429, "Demasiados intentos. Vuelve a intentarlo más tarde.")
    return response


def provider_account(data) -> Account:
    if not isinstance(data, dict) or not isinstance(data.get("email"), str):
        raise HTTPException(503, "Supabase Auth devolvió una sesión inválida.")
    try:
        account = Account(id=data.get("id"), username=data["email"].split("@", 1)[0])
        account.avatar_url = avatar_url(account.id)
        return account
    except ValidationError:
        raise HTTPException(503, "Supabase Auth devolvió una sesión inválida.") from None


def optional_account(request: Request) -> Account | None:
    token = request.cookies.get(ACCESS_COOKIE)
    if not token:
        return None
    result = auth_request("GET", "user", token)
    return provider_account(result.json()) if result.is_success else None


def require_account(account: Account | None = Depends(optional_account)) -> Account:
    if account is None:
        raise HTTPException(401, "Inicia sesión para continuar.")
    return account


def set_session(request: Request, response: Response, data) -> Account:
    account = provider_account(data.get("user"))
    access = data.get("access_token")
    refresh = data.get("refresh_token")
    expiry = data.get("expires_in")
    if not isinstance(access, str) or not isinstance(refresh, str) or not isinstance(expiry, int) or expiry <= 0:
        raise HTTPException(503, "Supabase Auth devolvió una sesión inválida.")
    secure = request.url.scheme == "https" or request.headers.get("x-forwarded-proto") == "https"
    attributes = {"httponly": True, "secure": secure, "samesite": "lax"}
    response.set_cookie(ACCESS_COOKIE, access, max_age=expiry, path="/api", **attributes)
    response.set_cookie(REFRESH_COOKIE, refresh, max_age=30 * 24 * 60 * 60, path="/api/auth", **attributes)
    return account


def clear_session(response: Response):
    response.delete_cookie(ACCESS_COOKIE, path="/api", httponly=True)
    response.delete_cookie(REFRESH_COOKIE, path="/api/auth", httponly=True)
