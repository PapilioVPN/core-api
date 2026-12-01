"""Bind registry operations and native persistence to the request."""

from dishka import Provider, Scope, provide

from src.settings.config import CoreSettings
from src.shared.utils.asyncio.threads import ThreadRunner

from .app.interfaces.credentials import INodeKeyCipher
from .app.interfaces.repositories import INodeRepository
from .app.pipelines.batch import NodeBatchPipeline
from .app.services.archive import NodeArchiveService
from .app.services.crud import NodeService, NodeWriteService
from .app.services.order import NodeOrderService
from .app.services.search import NodeSearchService
from .infra.crypto.credentials import NodeKeyCipher
from .infra.grpc.channel import NodeChannel
from .infra.pg.repositories.crud import NodeRepository


class RegistryProvider(Provider):
    scope = Scope.REQUEST

    repo = provide(NodeRepository, provides=INodeRepository)
    nodes = provide(NodeService)
    writes = provide(NodeWriteService)
    archive = provide(NodeArchiveService)
    batch = provide(NodeBatchPipeline, scope=Scope.APP)
    order = provide(NodeOrderService)
    search = provide(NodeSearchService)
    channels = provide(NodeChannel, scope=Scope.APP)

    @provide(scope=Scope.APP)
    def cipher(
        self, settings: CoreSettings, threads: ThreadRunner
    ) -> INodeKeyCipher:
        """Bind native key protection to the deployment key."""
        return NodeKeyCipher(settings.crypto, threads)
