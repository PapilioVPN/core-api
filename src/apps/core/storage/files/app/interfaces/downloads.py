"""The context-owned file transfer contract."""

from contextlib import AbstractAsyncContextManager
from typing import Protocol

from src.apps.core.storage.files.domain.models.downloads import FileDownload


class IFileDownload(Protocol):
    def open(self, id: int) -> AbstractAsyncContextManager[FileDownload]:
        """Open a bounded native byte stream after resolving metadata.

        Args:
            id: Internal logical file identity; consumer owns authorization.
        Returns:
            An async context yielding metadata and a stream from byte zero.
            Keep it open while consuming bounded receive() calls. Its stream
            is closed on completion, consumer failure or cancellation.
        Raises:
            NotFoundException: A file/content record or original provider
                configuration is absent.
            ValidationException: Recorded S3 location/configuration is invalid.
            Exception: File/SDK access fails; stored metadata is preserved.
        """
        ...
