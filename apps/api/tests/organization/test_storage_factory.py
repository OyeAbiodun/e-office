"""Storage factory and local adapter security regression tests."""

import io

import pytest

from meetinghq_api.core.config import Settings
from meetinghq_api.modules.storage.factory import build_storage_provider
from meetinghq_api.modules.storage.local import LocalStorageProvider


def test_factory_selects_local_storage_for_development(tmp_path) -> None:
    settings = Settings(
        environment="local",
        storage_provider="local",
        local_storage_path=str(tmp_path),
        jwt_secret="test-secret-value-that-is-long-enough",
    )
    provider = build_storage_provider(settings)
    assert isinstance(provider, LocalStorageProvider)


@pytest.mark.parametrize("environment", ["staging", "production"])
def test_factory_rejects_local_storage_outside_development(environment: str, tmp_path) -> None:
    settings = Settings(
        environment=environment,
        storage_provider="local",
        local_storage_path=str(tmp_path),
        jwt_secret="test-secret-value-that-is-long-enough",
        secure_cookies=True,
        auth_rate_limit_fail_closed=True,
        web_app_url="https://example.test",
        api_cors_origins=["https://example.test"],
        trusted_hosts=["example.test"],
    )
    with pytest.raises(RuntimeError, match="not permitted"):
        build_storage_provider(settings)


def test_factory_fails_closed_for_unimplemented_provider() -> None:
    settings = Settings(
        environment="local",
        storage_provider="s3",
        jwt_secret="test-secret-value-that-is-long-enough",
    )
    with pytest.raises(RuntimeError, match="no validated adapter"):
        build_storage_provider(settings)


@pytest.mark.asyncio
async def test_local_storage_rejects_traversal_and_size_mismatch(tmp_path) -> None:
    provider = LocalStorageProvider(str(tmp_path), "/api/v1/storage", "test-secret")
    with pytest.raises(ValueError, match="Invalid storage key"):
        provider.resolve("../outside")

    with pytest.raises(ValueError, match="File size mismatch"):
        await provider.put(
            "organizations/tenant/documents",
            io.BytesIO(b"short"),
            "application/octet-stream",
            100,
        )
    assert not list(tmp_path.rglob("*")) or not [p for p in tmp_path.rglob("*") if p.is_file()]


@pytest.mark.asyncio
async def test_local_storage_upload_delete_round_trip(tmp_path) -> None:
    provider = LocalStorageProvider(str(tmp_path), "/api/v1/storage", "test-secret")
    stored = await provider.put(
        "organizations/tenant/avatars",
        io.BytesIO(b"avatar"),
        "image/png",
        6,
    )
    target = provider.resolve(stored.key)
    assert target.read_bytes() == b"avatar"
    assert target.stat().st_mode & 0o777 == 0o600
    await provider.delete(stored.key)
    assert not target.exists()
