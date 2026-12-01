"""Read the selected Xray instance outside the registry's database scope."""

from dishka import AsyncContainer
from papilio.errors.exceptions import ValidationException
from papilio.infra.scopes import Inject, request_scoped

from src.apps.network.nodes.registry.app.services.crud import NodeService
from src.apps.network.nodes.registry.domain.models.db import NodeModel

from ...domain.models.status import StatusResult
from ..interfaces.gateway import IXrayGateway


class StatusPipeline:
    def __init__(
        self, container: AsyncContainer, gateway: IXrayGateway
    ) -> None:
        self.container = container
        self.gateway = gateway

    async def read(self, node_id: int, instance_id: str) -> StatusResult:
        """Ask the selected node for its current Xray instance status.

        Args:
            node_id: Registered management endpoint identity.
            instance_id: Exact Node-configured Xray instance name.

        Returns:
            The observed instance or a typed gateway outcome.

        Raises:
            NotFoundException: The registered node is absent.
            ValidationException: The registered node is disabled.
        """
        node = await self._node(node_id)
        result = await self.gateway.status(node, instance_id)
        return result

    @request_scoped
    async def _node(
        self, id: int, *, nodes: NodeService = Inject()
    ) -> NodeModel:
        node = await nodes.get_by_id(id)
        if not node.is_enabled:
            raise ValidationException(
                message="Enable this node before reading Xray status.",
                message_code="node_disabled",
                loc=["is_enabled"],
            )
        return node
