"""Application boundary for Xray instance observations and operations."""

from typing import Protocol

from src.apps.network.nodes.registry.domain.models.db import NodeModel

from ...domain.models.operations import OperationOutcome
from ...domain.models.status import StatusResult


class IXrayGateway(Protocol):
    async def status(
        self, node: NodeModel, instance_id: str
    ) -> StatusResult: ...

    async def start(
        self, node: NodeModel, instance_id: str
    ) -> OperationOutcome: ...

    async def stop(
        self, node: NodeModel, instance_id: str
    ) -> OperationOutcome: ...
