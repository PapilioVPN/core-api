"""Read the selected registry record before contacting its host service."""

from asyncio import TaskGroup
from collections.abc import Sequence

from dishka import AsyncContainer
from papilio.errors.exceptions import ValidationException
from papilio.infra.scopes import Inject, request_scoped
from papilio.schemas.results import BatchResultType

from src.apps.network.nodes.registry.app.services.crud import NodeService
from src.apps.network.nodes.registry.domain.models.db import NodeModel

from ...domain.dtos.batch import InfoBatch
from ...domain.enums.status import INFO_MESSAGES, InfoStatus
from ...domain.models.host import HostInfo, InfoResult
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

    async def batch(
        self, data: InfoBatch
    ) -> BatchResultType[HostInfo, ValidationException]:
        """Read the selected nodes concurrently after a single registry query.

        Args:
            data: Up to twenty node IDs in the panel's selection order.

        Returns:
            Host snapshots in request order and indexed per-node errors.
            Repeated IDs share one observation.

        Raises:
            ValidationException: Every requested snapshot failed.
        """
        nodes = await self._nodes(data.ids)
        async with TaskGroup() as group:
            pending = {
                id: group.create_task(self.gateway.read(node))
                for id, node in nodes.items()
                if node.is_enabled
            }
        results = {id: task.result() for id, task in pending.items()}
        items = []
        errors = []
        for index, id in enumerate(data.ids):
            result = results.get(id)
            if result is not None and result.info is not None:
                items.append(result.info)
                continue
            status = InfoStatus.DISABLED
            if result is not None:
                status = result.status
            elif id not in nodes:
                status = InfoStatus.NOT_FOUND
            errors.append(
                ValidationException(
                    message=INFO_MESSAGES[status],
                    message_code=status.value,
                    loc=["ids", index],
                    input=id,
                )
            )
        if not items:
            raise ValidationException.get_invalid_input(errors)
        return BatchResultType(
            items=items,
            errors=errors,
            item_ids={item.node_id for item in items},
        )

    @request_scoped
    async def _nodes(
        self, ids: Sequence[int], *, nodes: NodeService = Inject()
    ) -> dict[int, NodeModel]:
        rows = await nodes.find_by_ids(tuple(dict.fromkeys(ids)))
        return {node.id: node for node in rows}

    @request_scoped
    async def _node(
        self, id: int, *, nodes: NodeService = Inject()
    ) -> NodeModel:
        node = await nodes.get_by_id(id)
        if not node.is_enabled:
            raise ValidationException(
                message=INFO_MESSAGES[InfoStatus.DISABLED],
                message_code=InfoStatus.DISABLED.value,
                loc=["is_enabled"],
            )
        return node
