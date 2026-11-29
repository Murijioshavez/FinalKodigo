from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Request, Response
from starlette.concurrency import run_in_threadpool

from api.core.auth import (ACCESS_COOKIE, REFRESH_COOKIE, auth_request, clear_session,
                           optional_account, require_account, same_origin, set_session)
from api.models.schemas import Account, Credentials, ProfileUpdate
from api.services.account_service import register_account, rename_account, sign_in
from api.services.avatars import MAX_UPLOAD, read_avatar, remove_avatar, upload_avatar

router = APIRouter(prefix="/auth", tags=["Autenticación"], dependencies=[Depends(same_origin)])


@router.post("/signup", status_code=201, summary="Crear una cuenta e iniciar su sesión")
def signup(credentials: Credentials, request: Request, response: Response):
    data = register_account(credentials)
    try:
        return {"account": set_session(request, response, data)}
    except HTTPException:
        raise HTTPException(503, "La cuenta se creó. Intenta iniciar sesión.") from None


@router.post("/login", summary="Iniciar sesión con usuario y contraseña")
def login(credentials: Credentials, request: Request, response: Response):
    return {"account": set_session(request, response, sign_in(credentials))}


@router.patch("/profile", summary="Actualizar el usuario de la cuenta autenticada")
def update_profile(profile: ProfileUpdate, account: Account = Depends(require_account)):
    return {"account": rename_account(profile, account)}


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
