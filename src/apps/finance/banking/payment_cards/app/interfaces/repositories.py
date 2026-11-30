"""PostgreSQL contracts consumed by the application services."""

from collections.abc import Mapping, Sequence
from typing import Protocol

from papilio.schemas.results import PagedType

from src.apps.finance.banking.payment_cards.domain.models.db import (
    PaymentCardModel,
)


class IPaymentCardRepository(Protocol):
    async def create(self, data: PaymentCardModel) -> PaymentCardModel: ...

    async def find_by_number(self, number: str) -> PaymentCardModel | None: ...

    async def get_by_id(self, id: int) -> PaymentCardModel | None: ...

    async def get_by_ids(
        self, ids: Sequence[int]
    ) -> Sequence[PaymentCardModel]: ...

    async def list(
        self,
        *,
        limit: int,
        offset: int,
        q: str | None,
        bank_id: int | None,
        is_active: bool | None,
        allow_manual: bool | None,
        allow_auto: bool | None,
    ) -> PagedType[PaymentCardModel]: ...

    async def remove_by_id(self, id: int) -> PaymentCardModel | None: ...

    async def update_by_id(
        self, id: int, changes: Mapping[str, object]
    ) -> PaymentCardModel | None: ...
