"""Application boundary for Xray instance observations."""

from typing import Protocol

from src.apps.network.nodes.registry.domain.models.db import NodeModel

from ...domain.models.start import StartOutcome
from ...domain.models.status import StatusResult


class IXrayGateway(Protocol):
    async def status(
        self, node: NodeModel, instance_id: str
    ) -> StatusResult: ...

    async def start(
        self, node: NodeModel, instance_id: str
    ) -> StartOutcome: ...
