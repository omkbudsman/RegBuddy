"""Object storage abstraction."""

from typing import Protocol, runtime_checkable


@runtime_checkable
class ObjectStorage(Protocol):
    def put_bytes(self, key: str, data: bytes, content_type: str | None = None) -> str:
        """Store bytes; return storage URI."""

    def get_bytes(self, key: str) -> bytes:
        """Read object by key."""

    def exists(self, key: str) -> bool:
        """Return True if object exists."""

    def uri_for_key(self, key: str) -> str:
        """Return canonical URI for a key (for source_documents.storage_uri)."""
