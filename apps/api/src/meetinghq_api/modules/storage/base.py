"""Common contract for private file storage adapters."""

from dataclasses import dataclass
from typing import BinaryIO, Protocol


@dataclass(frozen=True)
class StoredObject:
    key: str
    url: str
    content_type: str
    size: int


class StorageProvider(Protocol):
    async def put(
        self, prefix: str, stream: BinaryIO, content_type: str, size: int
    ) -> StoredObject: ...

    async def delete(self, key: str) -> None: ...
