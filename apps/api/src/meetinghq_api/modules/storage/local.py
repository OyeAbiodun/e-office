"""Private local file storage for development and testing."""

import asyncio
import hashlib
import hmac
import os
import re
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import BinaryIO
from urllib.parse import quote


@dataclass(frozen=True)
class StoredObject:
    key: str
    url: str
    content_type: str
    size: int


def sign_storage_key(key: str, secret: str) -> str:
    return hmac.new(secret.encode(), key.encode(), hashlib.sha256).hexdigest()


class LocalStorageProvider:
    def __init__(self, root: str, public_url: str, secret: str) -> None:
        self.root = Path(root).resolve()
        self.public_url = public_url.rstrip("/")
        self.secret = secret

    def resolve(self, key: str) -> Path:
        parts = key.split("/")
        if not all(re.fullmatch(r"[A-Za-z0-9_-]+", part) for part in parts):
            raise ValueError("Invalid storage key")
        target = self.root.joinpath(*parts).resolve()
        if self.root not in target.parents:
            raise ValueError("Invalid storage path")
        return target

    async def put(
        self, prefix: str, stream: BinaryIO, content_type: str, size: int
    ) -> StoredObject:
        if size < 0:
            raise ValueError("Invalid file size")
        key = f"{prefix}/{uuid.uuid4().hex}"
        target = self.resolve(key)

        def write() -> None:
            target.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
            fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            try:
                with os.fdopen(fd, "wb") as output:
                    remaining = size
                    while remaining:
                        chunk = stream.read(min(remaining, 65536))
                        if not chunk:
                            raise ValueError("File size mismatch")
                        output.write(chunk)
                        remaining -= len(chunk)
                    if stream.read(1):
                        raise ValueError("File size mismatch")
            except BaseException:
                target.unlink(missing_ok=True)
                raise

        await asyncio.to_thread(write)
        signature = sign_storage_key(key, self.secret)
        return StoredObject(
            key, f"{self.public_url}/{quote(key)}?signature={signature}", content_type, size
        )

    async def delete(self, key: str) -> None:
        target = self.resolve(key)
        await asyncio.to_thread(target.unlink, missing_ok=True)
