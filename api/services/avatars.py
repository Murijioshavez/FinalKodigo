from hashlib import sha256
from io import BytesIO
from uuid import UUID

import httpx
from fastapi import HTTPException, Response
from PIL import Image, ImageOps, UnidentifiedImageError

from api.core.config import settings

BUCKET = "bracketmaker-avatars"
MAX_UPLOAD = 4 * 1024 * 1024


def avatar_handle(account_id: UUID) -> str:
    return sha256(account_id.bytes).hexdigest()


def avatar_url(account_id: UUID) -> str:
    return f"/api/auth/avatars/{avatar_handle(account_id)}"


def storage_request(method, path, **kwargs):
    config = settings()
    key = config.supabase_secret_key.get_secret_value()
    if not config.supabase_url or not key:
        raise HTTPException(503, "Configura Supabase Storage para usar fotos de perfil.")
    headers = {"apikey": key, **kwargs.pop("headers", {})}
    if not key.startswith("sb_secret_"):
        headers["Authorization"] = f"Bearer {key}"
    try:
        return httpx.request(method, f"{config.supabase_url.rstrip('/')}/storage/v1/{path}",
                             headers=headers, timeout=8, **kwargs)
    except httpx.HTTPError:
        raise HTTPException(503, "No se pudo acceder a Supabase Storage.") from None


def ensure_bucket():
    result = storage_request("GET", f"bucket/{BUCKET}")
    if result.is_success:
        return
    if result.status_code not in {400, 404}:
        raise HTTPException(503, "No se pudo acceder al espacio de avatares.")
    created = storage_request("POST", "bucket", json={"id": BUCKET, "name": BUCKET, "public": False,
                                                       "allowed_mime_types": ["image/webp"], "file_size_limit": 262144})
    if not created.is_success and not storage_request("GET", f"bucket/{BUCKET}").is_success:
        raise HTTPException(503, "No se pudo preparar el espacio de avatares.")


def upload_avatar(account_id: UUID, raw: bytes):
    try:
        with Image.open(BytesIO(raw), formats=["JPEG", "PNG", "WEBP"]) as image:
            if image.width * image.height > 24_000_000:
                raise HTTPException(422, "La foto tiene demasiados píxeles.")
            thumbnail = ImageOps.fit(ImageOps.exif_transpose(image).convert("RGBA"), (256, 256))
            output = BytesIO()
            thumbnail.save(output, format="WEBP", quality=82)
    except (UnidentifiedImageError, Image.DecompressionBombError, OSError, ValueError):
        raise HTTPException(422, "Elige una imagen JPG, PNG o WebP válida.") from None
    ensure_bucket()
    result = storage_request("POST", f"object/{BUCKET}/{avatar_handle(account_id)}.webp",
                             content=output.getvalue(), headers={"Content-Type": "image/webp", "x-upsert": "true"})
    if not result.is_success:
        raise HTTPException(503, "No se pudo guardar la foto de perfil.")


def remove_avatar(account_id: UUID):
    result = storage_request("DELETE", f"object/{BUCKET}", json={"prefixes": [f"{avatar_handle(account_id)}.webp"]})
    if not result.is_success and result.status_code not in {400, 404}:
        raise HTTPException(503, "No se pudo retirar la foto de perfil.")


def read_avatar(handle: str) -> Response:
    headers = {"Cache-Control": "public, max-age=30", "X-Content-Type-Options": "nosniff"}
    try:
        result = storage_request("GET", f"object/authenticated/{BUCKET}/{handle}.webp")
    except HTTPException:
        return Response(status_code=204, headers=headers)
    if result.is_success:
        return Response(result.content, media_type="image/webp", headers=headers)
    return Response(status_code=204, headers=headers)
