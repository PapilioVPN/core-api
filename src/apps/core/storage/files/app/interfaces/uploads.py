"""The context-owned file transfer contract."""

from collections.abc import Awaitable, Callable
from contextlib import AbstractAsyncContextManager
from typing import Protocol

from anyio.abc import ByteReceiveStream

from src.apps.core.storage.files.domain.dtos.uploads import FileUpload
from src.apps.core.storage.files.domain.models.staging import StagedFile
from src.apps.core.storage.files.domain.models.uploads import FileUploadResult


class IFileStager(Protocol):
    def stage(
        self, source: ByteReceiveStream, *, max_bytes: int
    ) -> AbstractAsyncContextManager[StagedFile]:
        """Yield a temporary file, its digest and its size."""
        ...


class IFileUpload(Protocol):
    async def upload(
        self,
        source: ByteReceiveStream,
        data: FileUpload,
        *,
        max_bytes: int,
        validator: Callable[[StagedFile], Awaitable[None]] | None = None,
    ) -> FileUploadResult:
        """Stage/hash a stream and commit an independent logical reference.

        Args:
            source: Borrowed stream; the caller owns closure and access policy.
            data: Original name and declared MIME. Consumer owns MIME policy.
            max_bytes: Explicit byte limit; zero permits only empty content.
            validator: Optional owner-specific read-only content check, called
                once after staging and before deduplication/publication.
        Returns:
            Committed logical file and stable URL. Equal content reuses its
            original location and URL without an additional query.
        Raises:
            ConflictException: Existing storage key has no content record,
                or concurrent content registration wins the unique constraint.
            ValidationException: A public root is missing/invalid for a new
                upload, or existing content has no recorded URL.
            Exception: Stream, staging, storage and SQL failures propagate.
                Published files survive later SQL failure; no deletion/adoption
                or distributed transaction is implied.
        """
        ...
