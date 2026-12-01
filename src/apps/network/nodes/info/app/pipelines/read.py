"""Read the selected registry record before contacting its host service."""

from dishka import AsyncContainer
from papilio.errors.exceptions import ValidationException
from papilio.infra.scopes import Inject, request_scoped

from src.apps.network.nodes.registry.app.services.crud import NodeService
from src.apps.network.nodes.registry.domain.models.db import NodeModel

from ...domain.models.host import InfoResult
from ..interfaces.gateway import IInfoGateway


class InfoPipeline:
    def __init__(
        self, container: AsyncContainer, gateway: IInfoGateway
    ) -> None:
        self.container = container
        self.gateway = gateway

    async def read(self, id: int) -> InfoResult:
        """Read one live snapshot, outside the registry's database scope."""
        node = await self._node(id)
        result = await self.gateway.read(node)
        return result

    @request_scoped
    async def _node(
        self, id: int, *, nodes: NodeService = Inject()
    ) -> NodeModel:
        node = await nodes.get_by_id(id)
        if not node.is_enabled:
            raise ValidationException(
                message="Enable this node before reading host information.",
                message_code="node_disabled",
                loc=["is_enabled"],
            )
        return node
