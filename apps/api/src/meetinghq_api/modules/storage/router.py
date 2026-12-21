"""Authenticated delivery of explicitly allowed local storage objects."""

import asyncio
import hmac
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse

from meetinghq_api.core.config import Settings, get_settings
from meetinghq_api.modules.auth.presentation.dependencies import CurrentUser
from meetinghq_api.modules.storage.local import LocalStorageProvider, sign_storage_key

router = APIRouter(prefix="/storage", tags=["storage"])
AppSettings = Annotated[Settings, Depends(get_settings)]


@router.get("/{key:path}", response_class=FileResponse)
async def download(
    key: str, user: CurrentUser, settings: AppSettings, signature: str = ""
) -> FileResponse:
    # Sensitive attachments must use their record-authorized module endpoints.
    parts = key.split("/")
    if (
        settings.storage_provider != "local"
        or len(parts) != 4
        or parts[:2] != ["organizations", str(user.organization_id)]
        or parts[2] not in {"avatars", "documents"}
        or not hmac.compare_digest(signature, sign_storage_key(key, settings.jwt_secret))
    ):
        raise HTTPException(status_code=404, detail="File not found")
    provider = LocalStorageProvider(
        settings.local_storage_path, settings.public_storage_url, settings.jwt_secret
    )
    try:
        target = provider.resolve(key)
    except ValueError as error:
        raise HTTPException(status_code=404, detail="File not found") from error
    if not await asyncio.to_thread(target.is_file):
        raise HTTPException(status_code=404, detail="File not found")
    return FileResponse(
        target,
        media_type="application/octet-stream",
        headers={"Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff"},
    )
