"""Construct supported storage adapters from validated runtime settings."""

from meetinghq_api.core.config import Settings
from meetinghq_api.modules.storage.base import StorageProvider
from meetinghq_api.modules.storage.local import LocalStorageProvider


def build_storage_provider(settings: Settings) -> StorageProvider:
    """Build the configured adapter; unsupported providers fail closed."""
    if settings.storage_provider == "local":
        if settings.environment in {"staging", "production"}:
            raise RuntimeError(
                "Local storage is not permitted outside development and tests"
            )
        return LocalStorageProvider(
            settings.local_storage_path,
            settings.public_storage_url,
            settings.jwt_secret,
        )
    raise RuntimeError(
        f"Storage provider '{settings.storage_provider}' has no validated adapter"
    )
