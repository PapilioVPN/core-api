"""Storage boundaries for tracked Xray Starts."""

from datetime import datetime
from typing import Protocol
from uuid import UUID

from ...domain.models.db import XrayStartOperationModel
from ...domain.models.start import StartOutcome


class IStartRepository(Protocol):
    async def find_request(
        self, node_id: int, instance_id: str, key: UUID
    ) -> XrayStartOperationModel | None: ...

    async def find_operation(
        self, node_id: int, instance_id: str, id: int
    ) -> XrayStartOperationModel | None: ...

    async def admit(
        self, data: XrayStartOperationModel
    ) -> XrayStartOperationModel | None: ...

    async def expire(
        self, node_id: int, instance_id: str, now: datetime
    ) -> XrayStartOperationModel | None: ...

    async def claim(
        self, id: int, *, now: datetime, deadline: datetime
    ) -> XrayStartOperationModel | None: ...

    async def finish(
        self, id: int, outcome: StartOutcome, *, now: datetime
    ) -> XrayStartOperationModel | None: ...
