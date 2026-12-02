"""Storage boundaries for tracked Xray operations."""

from datetime import datetime
from typing import Protocol
from uuid import UUID

from ...domain.enums.operations import OperationAction
from ...domain.models.db import XrayOperationModel
from ...domain.models.operations import OperationOutcome


class IOperationRepository(Protocol):
    async def find_request(
        self, node_id: int, instance_id: str, key: UUID
    ) -> XrayOperationModel | None: ...

    async def find_operation(
        self, node_id: int, instance_id: str, id: int, action: OperationAction
    ) -> XrayOperationModel | None: ...

    async def admit(
        self, data: XrayOperationModel
    ) -> XrayOperationModel | None: ...

    async def expire(
        self, node_id: int, instance_id: str, now: datetime
    ) -> XrayOperationModel | None: ...

    async def claim(
        self,
        id: int,
        action: OperationAction,
        *,
        now: datetime,
        deadline: datetime,
    ) -> XrayOperationModel | None: ...

    async def finish(
        self, id: int, outcome: OperationOutcome, *, now: datetime
    ) -> XrayOperationModel | None: ...
