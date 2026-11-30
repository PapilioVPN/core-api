"""Persistence contract for reusable duration definitions."""

from collections.abc import Sequence
from typing import Protocol

from papilio.schemas.results import PagedType

from src.apps.shop.products.durations.domain.enums.start import DurationStart
from src.apps.shop.products.durations.domain.models.db import DurationModel


class IDurationRepository(Protocol):
    async def insert(self, data: DurationModel) -> DurationModel | None: ...

    async def find_by_terms(
        self, days: int, starts_on: DurationStart
    ) -> DurationModel | None: ...

    async def get_by_id(self, id: int) -> DurationModel | None: ...

    async def get_by_ids(
        self, ids: Sequence[int]
    ) -> Sequence[DurationModel]: ...

    async def list(
        self,
        *,
        limit: int,
        offset: int = 0,
        days: int | None = None,
        min_days: int | None = None,
        max_days: int | None = None,
    ) -> PagedType[DurationModel]: ...
