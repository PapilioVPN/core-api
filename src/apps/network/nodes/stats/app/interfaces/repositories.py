"""Persistence used by node history collection and chart reads."""

from collections.abc import Sequence
from datetime import datetime
from typing import Protocol

from ...domain.models.chart import Window
from ...domain.models.collect import StatTarget
from ...domain.models.db import StatModel


class IStatsRepository(Protocol):
    async def due(
        self, bucket: datetime, limit: int
    ) -> Sequence[StatTarget]: ...

    async def save(self, data: Sequence[StatModel]) -> Sequence[StatModel]: ...

    async def read(self, id: int, window: Window) -> Sequence[StatModel]: ...

    async def prune(self, before: datetime, limit: int) -> tuple[int, ...]: ...
