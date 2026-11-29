from fastapi import HTTPException

from api.core.auth import auth_request, provider_account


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


def password_payload(credentials):
    return {"email": username_email(credentials.username), "password": credentials.password.get_secret_value()}


def password_session(payload):
    return auth_request("POST", "token", params={"grant_type": "password"}, json=payload)


def register_account(credentials):
    payload = password_payload(credentials)
    if len(payload["password"]) < 8:
        raise HTTPException(422, "La contraseña debe tener al menos 8 caracteres.")
    result = auth_request("POST", "admin/users", admin=True, json={**payload, "email_confirm": True})
    if not result.is_success:
        identity_error(result)
        raise HTTPException(422, "No se pudo crear la cuenta. Revisa el usuario y la contraseña.")
    try:
        session = password_session(payload)
        if session.is_success:
            return session.json()
    except (HTTPException, ValueError):
        pass
    raise HTTPException(503, "La cuenta se creó. Intenta iniciar sesión.")


def sign_in(credentials):
    result = password_session(password_payload(credentials))
    if not result.is_success:
        raise HTTPException(401, "Usuario o contraseña incorrectos.")
    return result.json()


def rename_account(profile, account):
    result = auth_request("PUT", f"admin/users/{account.id}", admin=True,
                          json={"email": username_email(profile.username), "email_confirm": True})
    if not result.is_success:
        identity_error(result)
        raise HTTPException(422, "No se pudo actualizar el nombre de usuario.")
    return provider_account(result.json())
