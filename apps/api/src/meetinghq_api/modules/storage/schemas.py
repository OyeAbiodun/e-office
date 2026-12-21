"""Validated contracts for Super Admin storage management."""

import uuid
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class StorageProviderCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100, pattern=r"^[A-Za-z0-9 _.-]+$")
    provider_type: Literal["local", "s3", "gcs", "azure"]
    configuration: dict[str, str | int | bool] = Field(default_factory=dict)
    credential_reference: str | None = Field(default=None, max_length=500)


class StorageProviderResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    provider_type: str
    status: str
    configuration: dict[str, object]
    credential_reference: str | None
