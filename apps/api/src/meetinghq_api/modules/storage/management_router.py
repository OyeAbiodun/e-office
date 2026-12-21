"""Super Admin-only storage provider registry endpoints.

Cloud providers remain non-activatable until their adapters and credential
backends have passed their own integration tests.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from meetinghq_api.infrastructure.database import get_database_session
from meetinghq_api.modules.auth.presentation.dependencies import CurrentUser
from meetinghq_api.modules.storage.models import (
    StorageProviderConfig,
    StorageProviderStatus,
    StorageProviderType,
)
from meetinghq_api.modules.storage.schemas import StorageProviderCreate, StorageProviderResponse
from meetinghq_api.modules.users.models import User

router = APIRouter(prefix="/platform/storage", tags=["platform-storage"])
Session = Annotated[AsyncSession, Depends(get_database_session)]


def require_super_admin(user: User) -> None:
    if not any(role.name.casefold() == "super admin" for role in user.roles):
        raise HTTPException(status_code=403, detail="Platform Super Admin access required")


@router.get("/providers", response_model=list[StorageProviderResponse])
async def list_providers(session: Session, user: CurrentUser) -> list[StorageProviderConfig]:
    require_super_admin(user)
    result = await session.scalars(
        select(StorageProviderConfig).order_by(StorageProviderConfig.name)
    )
    return list(result.all())


@router.post(
    "/providers",
    response_model=StorageProviderResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_provider(
    body: StorageProviderCreate, session: Session, user: CurrentUser
) -> StorageProviderConfig:
    require_super_admin(user)
    # Never accept raw credentials in this endpoint or persist them in PostgreSQL JSON.
    allowed_configuration = {"root_path", "public_url"} if body.provider_type == "local" else set()
    if set(body.configuration) - allowed_configuration:
        raise HTTPException(
            status_code=422,
            detail="Unsupported provider configuration keys; secrets must use a secret manager",
        )
    if body.credential_reference and not body.credential_reference.startswith(
        ("secretmanager://", "vault://")
    ):
        raise HTTPException(status_code=422, detail="Credential must be a secret-manager reference")
    provider = StorageProviderConfig(
        name=body.name,
        provider_type=StorageProviderType(body.provider_type),
        status=StorageProviderStatus.INACTIVE,
        configuration=body.configuration,
        credential_reference=body.credential_reference,
        created_by=user.id,
    )
    session.add(provider)
    try:
        await session.flush()
    except Exception as error:
        await session.rollback()
        raise HTTPException(status_code=409, detail="Provider name already exists") from error
    return provider


@router.post("/providers/{provider_id}/test")
async def test_provider(
    provider_id: str, session: Session, user: CurrentUser
) -> dict[str, str | bool]:
    require_super_admin(user)
    provider = await session.scalar(
        select(StorageProviderConfig).where(StorageProviderConfig.id == provider_id)
    )
    if provider is None:
        raise HTTPException(status_code=404, detail="Storage provider not found")
    if provider.provider_type != StorageProviderType.LOCAL:
        return {
            "success": False,
            "status": "unsupported",
            "message": "Provider adapter is not installed",
        }
    from meetinghq_api.modules.storage.local import LocalStorageProvider

    root = provider.configuration.get("root_path")
    public_url = provider.configuration.get("public_url", "/api/v1/storage")
    if not isinstance(root, str) or not root:
        raise HTTPException(status_code=422, detail="Local provider root_path is required")
    if not isinstance(public_url, str):
        raise HTTPException(status_code=422, detail="Invalid public_url")
    try:
        LocalStorageProvider(root, public_url, "health-check-only")
    except (OSError, ValueError) as error:
        return {"success": False, "status": "failed", "message": str(error)}
    return {
        "success": True,
        "status": "configured",
        "message": "Local provider configuration validated",
    }
