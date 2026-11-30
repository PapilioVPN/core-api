"""PostgreSQL contracts consumed by the application services."""

from collections.abc import Mapping, Sequence
from typing import Protocol

from papilio.schemas.results import PagedType

from src.apps.shop.customers.profiles.domain.models.db import CustomerModel


class ICustomerRepository(Protocol):
    async def create(self, data: CustomerModel) -> CustomerModel: ...

    async def get_by_id(self, id: int) -> CustomerModel | None: ...

    async def get_by_ids(
        self, ids: Sequence[int]
    ) -> Sequence[CustomerModel]: ...

    async def search(
        self,
        *,
        limit: int,
        offset: int,
        q: str | None,
        group_id: int | None,
        is_blocked: bool | None,
    ) -> PagedType[CustomerModel]: ...

    async def update_by_id(
        self, id: int, changes: Mapping[str, object]
    ) -> CustomerModel | None: ...
