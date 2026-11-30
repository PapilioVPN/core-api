"""Customer profile record operations for the administrator panel."""

from collections.abc import Sequence
from typing import Protocol

from src.apps.shop.customers.profiles.domain.dtos.profile import (
    ProfileCreate,
    ProfileUpdate,
)
from src.apps.shop.customers.profiles.domain.models.db import CustomerModel


class ICustomerService(Protocol):
    async def create(self, data: ProfileCreate) -> CustomerModel: ...

    async def get_by_id(self, id: int) -> CustomerModel: ...

    async def get_by_ids(
        self, ids: Sequence[int]
    ) -> Sequence[CustomerModel]: ...

    async def update(self, id: int, data: ProfileUpdate) -> CustomerModel: ...
