"""REQUEST-scoped capability dependencies."""

from dishka import Provider, Scope, provide

from src.apps.core.storage.files.app.interfaces.repositories import (
    IFileContentRepository,
    IFileLinkReader,
    IFileRepository,
)
from src.apps.core.storage.files.app.interfaces.services import (
    IFileContentService,
    IFileService,
)
from src.apps.core.storage.files.app.services.contents import (
    FileContentService,
)
from src.apps.core.storage.files.app.services.records import FileService
from src.apps.core.storage.files.infra.pg.repositories.contents import (
    FileContentRepository,
)
from src.apps.core.storage.files.infra.pg.repositories.records import (
    FileRepository,
)

from ..infra.pg.repositories.links import FileLinkReader


class StorageFileProvider(Provider):
    scope = Scope.REQUEST

    contents = provide(
        FileContentRepository,
        provides=IFileContentRepository,
        scope=Scope.REQUEST,
    )
    files = provide(
        FileRepository, provides=IFileRepository, scope=Scope.REQUEST
    )
    links = provide(
        FileLinkReader, provides=IFileLinkReader, scope=Scope.REQUEST
    )
    content_service = provide(
        FileContentService, provides=IFileContentService, scope=Scope.REQUEST
    )
    file_service = provide(
        FileService, provides=IFileService, scope=Scope.REQUEST
    )
