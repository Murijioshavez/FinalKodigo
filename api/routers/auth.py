from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Request, Response
from starlette.concurrency import run_in_threadpool

from api.core.auth import (ACCESS_COOKIE, REFRESH_COOKIE, auth_request, clear_session,
                           optional_account, provider_account, require_account, same_origin, set_session)
from api.models.schemas import Account, Credentials, ProfileUpdate
from api.services.avatars import MAX_UPLOAD, read_avatar, remove_avatar, upload_avatar

router = APIRouter(prefix="/auth", tags=["Autenticación"], dependencies=[Depends(same_origin)])


def username_email(username: str) -> str:
    return f"{username.lower()}@bracketmaker.invalid"


def identity_error(result):
    try:
        error_code = result.json().get("error_code")
    except (ValueError, AttributeError):
        error_code = None
    if error_code in {"email_exists", "user_already_exists"}:
        raise HTTPException(409, "Ese nombre de usuario ya está ocupado.")
    if result.status_code in {401, 403}:
        raise HTTPException(503, "El servidor no tiene acceso al registro de usuarios en Supabase.")


def password_payload(credentials: Credentials):
    return {
        "email": username_email(credentials.username),
        "password": credentials.password.get_secret_value(),
    }


def password_session(payload):
    return auth_request("POST", "token", params={"grant_type": "password"}, json=payload)


@router.post("/signup", status_code=201)
def signup(credentials: Credentials, request: Request, response: Response):
    payload = password_payload(credentials)
    if len(payload["password"]) < 8:
        raise HTTPException(422, "La contraseña debe tener al menos 8 caracteres.")
    result = auth_request("POST", "admin/users", admin=True, json={**payload, "email_confirm": True})
    if not result.is_success:
        identity_error(result)
        raise HTTPException(422, "No se pudo crear la cuenta. Revisa el usuario y la contraseña.")
    try:
        session_result = password_session(payload)
        if not session_result.is_success:
            raise HTTPException(503)
        return {"account": set_session(request, response, session_result.json())}
    except (HTTPException, ValueError):
        raise HTTPException(503, "La cuenta se creó. Intenta iniciar sesión.") from None


@router.post("/login")
def login(credentials: Credentials, request: Request, response: Response):
    result = password_session(password_payload(credentials))
    if not result.is_success:
        raise HTTPException(401, "Usuario o contraseña incorrectos.")
    return {"account": set_session(request, response, result.json())}


@router.patch("/profile")
def update_profile(profile: ProfileUpdate, account: Account = Depends(require_account)):
    result = auth_request("PUT", f"admin/users/{account.id}", admin=True,
                          json={"email": username_email(profile.username), "email_confirm": True})
    if not result.is_success:
        identity_error(result)
        raise HTTPException(422, "No se pudo actualizar el nombre de usuario.")
    return {"account": provider_account(result.json())}


@router.put("/profile/avatar")
async def put_avatar(request: Request, account: Account = Depends(require_account)):
    raw = bytearray()
    async for chunk in request.stream():
        if len(raw) + len(chunk) > MAX_UPLOAD:
            raise HTTPException(413, "La foto debe pesar como máximo 4 MB.")
        raw.extend(chunk)
    await run_in_threadpool(upload_avatar, account.id, bytes(raw))
    return {"account": account}


@router.delete("/profile/avatar")
def delete_avatar(account: Account = Depends(require_account)):
    remove_avatar(account.id)
    return {"account": account}


@router.get("/avatars/{handle}", include_in_schema=False)
def get_avatar(handle: Annotated[str, Path(pattern=r"^[a-f0-9]{64}$")]):
    return read_avatar(handle)


@router.post("/session")
def session(request: Request, response: Response, account: Account | None = Depends(optional_account)):
    if account:
        return {"account": account}
    refresh = request.cookies.get(REFRESH_COOKIE)
    if refresh:
        result = auth_request("POST", "token", params={"grant_type": "refresh_token"},
                              json={"refresh_token": refresh})
        if result.is_success:
            return {"account": set_session(request, response, result.json())}
        clear_session(response)
    return {"account": None}


@router.post("/logout")
def logout(request: Request, response: Response):
    token = request.cookies.get(ACCESS_COOKIE)
    if token:
        try:
            auth_request("POST", "logout", token, params={"scope": "local"})
        except HTTPException:
            pass
    clear_session(response)
    return {"account": None}
