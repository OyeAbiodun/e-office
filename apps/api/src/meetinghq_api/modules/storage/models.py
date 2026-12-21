"""Platform-wide storage provider configuration."""

import enum
import uuid
from datetime import datetime

from sqlalchemy import (
    JSON,
    DateTime,
    Enum,
    ForeignKey,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from meetinghq_api.infrastructure.database import Base


class StorageProviderType(enum.StrEnum):
    LOCAL = "local"
    S3 = "s3"
    GCS = "gcs"
    AZURE = "azure"


class StorageProviderStatus(enum.StrEnum):
    INACTIVE = "inactive"
    ACTIVE = "active"
    DISABLED = "disabled"


class StorageProviderConfig(Base):
    """Provider metadata; credentials are references, never secret values."""

    __tablename__ = "storage_providers"
    __table_args__ = (UniqueConstraint("name", name="uq_storage_providers_name"),)

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(100))
    provider_type: Mapped[StorageProviderType] = mapped_column(
        Enum(StorageProviderType, native_enum=False), index=True
    )
    status: Mapped[StorageProviderStatus] = mapped_column(
        Enum(StorageProviderStatus, native_enum=False),
        default=StorageProviderStatus.INACTIVE,
        index=True,
    )
    configuration: Mapped[dict[str, object]] = mapped_column(
        JSON().with_variant(JSONB(), "postgresql"), default=dict
    )
    credential_reference: Mapped[str | None] = mapped_column(String(500))
    created_by: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
