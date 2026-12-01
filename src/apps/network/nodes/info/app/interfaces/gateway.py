"""Read host data for one registered node."""

from typing import Protocol

from src.apps.network.nodes.registry.domain.models.db import NodeModel

from ...domain.models.host import InfoResult


class IInfoGateway(Protocol):
    async def read(self, node: NodeModel) -> InfoResult: ...
