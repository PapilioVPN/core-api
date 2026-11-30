"""Coordinate streaming, scoped SQL phases and the configured file adapter."""

from collections.abc import Awaitable, Callable
from urllib.parse import quote

from anyio.abc import ByteReceiveStream
from dishka import AsyncContainer
from papilio.errors.exceptions import ValidationException
from papilio.infra.db.tools.decorators import transactional
from papilio.infra.scopes import Inject, request_scoped
from pydantic import HttpUrl

from src.apps.core.storage.configs.app.interfaces.services import (
    IStorageConfigService,
)
from src.apps.core.storage.configs.domain.enums.backends import StorageBackend
from src.apps.core.storage.files.app.interfaces.local import ILocalFileStorage
from src.apps.core.storage.files.app.interfaces.s3 import IS3FileStorage
from src.apps.core.storage.files.app.interfaces.services import (
    IFileContentService,
    IFileService,
)
from src.apps.core.storage.files.app.interfaces.uploads import IFileStager
from src.apps.core.storage.files.app.validators.uploads import (
    FileUploadValidation,
)
from src.apps.core.storage.files.config import FileStorageConfig
from src.apps.core.storage.files.domain.dtos.uploads import FileUpload
from src.apps.core.storage.files.domain.models.db import (
    FileContentModel,
    FileModel,
)
from src.apps.core.storage.files.domain.models.staging import StagedFile
from src.apps.core.storage.files.domain.models.uploads import (
    FileUploadDestination,
    FileUploadResult,
)
from src.apps.core.storage.providers.app.interfaces.services import (
    IStorageProviderConfigService,
)


class FileUploadPipeline:
    def __init__(
        self,
        stager: IFileStager,
        local: ILocalFileStorage,
        s3: IS3FileStorage,
        container: AsyncContainer,
        config: FileStorageConfig,
    ) -> None:
        """Bind APP tools and scoped SQL operations without an open request.

        Args:
            stager: Stream hashing and operation-owned temporary files.
            local: Database-independent atomic local publication adapter.
            s3: Database-independent conditional S3 transfer adapter.
            container: APP source for short SQL phases.
            config: Native local settings with the explicit public file root.
        Returns:
            None. No request/session/stream is retained between operations.
        """
        self.stager = stager
        self.local = local
        self.s3 = s3
        self.container = container
        self.config = config

    async def upload(
        self,
        source: ByteReceiveStream,
        data: FileUpload,
        *,
        max_bytes: int,
        validator: Callable[[StagedFile], Awaitable[None]] | None = None,
    ) -> FileUploadResult:
        """Stage, resolve deduplication, publish if needed and commit metadata.

        Args:
            source: Caller-owned stream, consumed from its current position.
            data: Validated original name and declared MIME; no MIME inference.
            max_bytes: Owner-selected maximum bytes, including zero for EOF.
            validator: Read-only check of the existing staged file, before any
                SQL work or physical publication. Omission preserves behavior.
        Returns:
            Committed logical file and stable URL. Matching content is
            reused across destinations without another copy or configuration.
        Raises:
            Exception: Stream, limit, storage, configuration, collision and SQL
                failures propagate. Staging is cleaned; published bytes survive
                later SQL failure. The borrowed source is never closed here.
        """
        async with self.stager.stage(source, max_bytes=max_bytes) as staged:
            if validator is not None:
                await validator(staged)
            published = None
            destination = await self._prepare(staged.sha256)
            if destination is not None:
                published = await self._publish(
                    staged, destination, mime_type=data.mime_type
                )
            result = await self._complete(
                data, sha256=staged.sha256, published=published
            )
        return result

    async def _publish(
        self,
        staged: StagedFile,
        destination: FileUploadDestination,
        *,
        mime_type: str,
    ) -> FileContentModel | None:
        """Publish once and describe only the location actually used.

        Args:
            staged: Complete hashed source kept alive by the upload context.
            destination: Materialized selection; absent S3 means local storage.
            mime_type: Caller-declared MIME for the remote object.
        Returns:
            Trusted new metadata without credentials; None on an existing key.
            Completion separately checks for a committed matching content row.
        Raises:
            Exception: Physical adapter failures propagate without DB writes
                or a fallback destination. Accepted bytes are never deleted.
        """
        published = None
        connection = destination.s3_connection
        key = f"{staged.sha256[:2]}/{staged.sha256}"
        if connection is None:
            url = self._file_url(self.config.public_base_url, key)
            path = await self.local.save_if_absent(staged)
            if path is not None:
                published = FileContentModel(
                    sha256=staged.sha256,
                    size_bytes=staged.size_bytes,
                    backend=StorageBackend.LOCAL,
                    storage_key=str(path),
                    url=url,
                )
        else:
            config = connection.config
            url = self._file_url(config.public_base_url, key)
            key = await self.s3.save_if_absent(
                staged,
                config,
                storage_key=key,
                mime_type=mime_type,
            )
            if key is not None:
                published = FileContentModel(
                    sha256=staged.sha256,
                    size_bytes=staged.size_bytes,
                    backend=StorageBackend.S3,
                    storage_key=key,
                    url=url,
                    provider_id=connection.provider_id,
                    bucket=config.bucket,
                    endpoint_url=(
                        str(config.endpoint_url)
                        if config.endpoint_url
                        else None
                    ),
                    region_name=config.region_name,
                )
        return published

    @staticmethod
    def _file_url(public_base_url: HttpUrl | None, key: str) -> str:
        """Append a storage-relative key to its public bucket/directory root.

        Args:
            public_base_url: Public directory URL, separate from SDK endpoints.
            key: Relative object key; never an absolute local filesystem path.

        Returns:
            Stable URL, preserving the configured root's path prefix.

        Raises:
            ValidationException: No public root is configured, or it contains
                credentials, a query or a fragment instead of a directory URL.
        """
        if (
            public_base_url is None
            or public_base_url.username
            or public_base_url.password
            or public_base_url.query
            or public_base_url.fragment
        ):
            raise ValidationException(
                message="Configure a public file base URL without "
                "credentials, query or fragment",
                message_code="file_public_url_invalid",
                loc=["public_base_url"],
            )
        root = str(public_base_url).rstrip("/")
        url = f"{root}/{quote(key, safe='/')}"
        return url

    @request_scoped
    async def _prepare(
        self,
        sha256: str,
        *,
        contents: IFileContentService = Inject(),
        configs: IStorageConfigService = Inject(),
        providers: IStorageProviderConfigService = Inject(),
    ) -> FileUploadDestination | None:
        """Resolve a new destination and release SQL before physical transfer.

        Args:
            sha256: Digest produced by the owning staging operation.
            contents: Native request-owned content service.
            configs: Native request-owned global destination service.
            providers: Typed active connection service on the same request.
        Returns:
            None for registered content; otherwise a local or materialized S3
            destination. Existing content needs no current selection/provider.
        Raises:
            NotFoundException: New content has no selection or active provider.
            ValidationException: The active S3 configuration is unusable.
        """
        destination = None
        if not await contents.exists_by_sha256(sha256):
            backend = await configs.get_backend()
            connection = None
            if backend is StorageBackend.S3:
                connection = await providers.get_active_connection()
            destination = FileUploadDestination(s3_connection=connection)
        return destination

    @request_scoped
    @transactional
    async def _complete(
        self,
        data: FileUpload,
        *,
        sha256: str,
        published: FileContentModel | None,
        contents: IFileContentService = Inject(),
        files: IFileService = Inject(),
    ) -> FileUploadResult:
        """Commit content registration and a logical file together.

        Args:
            data: Validated name and declared MIME from the upload owner.
            sha256: Staged content digest, independent of the destination.
            published: Metadata of newly published bytes, including their
                original S3 location; None when no new publication occurred.
            contents: Fresh native request-owned content service.
            files: Logical file service sharing the same native request/UoW.
        Returns:
            A committed logical reference and the original content URL,
            without changing its destination or reading additional settings.
        Raises:
            ConflictException: No content or new publication exists, or another
                registration wins the SHA-256 unique constraint.
            ValidationException: Existing content has no recorded access URL.
            Exception: Failure before commit rolls back both registrations.
                Published bytes remain untouched for later explicit recovery.
        """
        content = await contents.find_by_sha256(sha256)
        if content is None:
            published = FileUploadValidation.published_content(
                sha256, published
            )
            content = await contents.create(published)
        url = FileUploadValidation.content_url(content)
        file = await files.create(
            FileModel(
                content_id=content.id,
                original_name=data.original_name,
                mime_type=data.mime_type,
            )
        )
        result = FileUploadResult(file=file, url=url)
        return result
