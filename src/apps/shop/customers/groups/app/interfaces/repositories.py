"""PostgreSQL contracts consumed by the application services."""

from collections.abc import Mapping, Sequence
from typing import Protocol

from papilio.schemas.results import PagedType

from src.apps.shop.customers.groups.domain.models.db import CustomerGroupModel


class ICustomerGroupRepository(Protocol):
    async def create(self, data: CustomerGroupModel) -> CustomerGroupModel: ...

    async def find_by_key(self, key: str) -> CustomerGroupModel | None: ...

    async def get_by_id(self, id: int) -> CustomerGroupModel | None: ...

    async def get_by_ids(
        self, ids: Sequence[int]
    ) -> Sequence[CustomerGroupModel]: ...

    async def list(
        self, *, limit: int, offset: int, q: str | None, is_active: bool | None
    ) -> PagedType[CustomerGroupModel]: ...

    async def remove_by_id(self, id: int) -> CustomerGroupModel | None: ...

    async def update_by_id(
        self, id: int, changes: Mapping[str, object]
    ) -> CustomerGroupModel | None: ...
