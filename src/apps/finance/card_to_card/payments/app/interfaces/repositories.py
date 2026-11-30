"""PostgreSQL contracts consumed by the application services."""

from datetime import datetime
from typing import Protocol

from papilio.schemas.results import PagedType

from src.apps.finance.card_to_card.payments.domain.dtos.payments import (
    CardPaymentList,
)
from src.apps.finance.card_to_card.payments.domain.enums.status import (
    PaymentStatus,
)
from src.apps.finance.card_to_card.payments.domain.models.db import (
    CardPaymentModel,
)
from src.apps.finance.card_to_card.payments.domain.models.search import (
    PaymentOptions,
)


class ICardPaymentRepository(Protocol):
    async def confirm_auto(
        self,
        *,
        transfer_id: int,
        card_id: int,
        amount: int,
        transferred_at: datetime,
        decided_at: datetime,
    ) -> CardPaymentModel | None: ...

    async def create(self, data: CardPaymentModel) -> CardPaymentModel: ...

    async def get_by_id(self, id: int) -> CardPaymentModel | None: ...

    async def list(
        self,
        data: CardPaymentList,
        *,
        as_of: datetime,
        limit: int,
        offset: int,
    ) -> PagedType[CardPaymentModel]: ...

    async def reserve(
        self, data: CardPaymentModel
    ) -> CardPaymentModel | None: ...

    async def reserved_amounts(
        self, *, first: int, last: int, expires_at: datetime
    ) -> set[int]: ...

    async def review(
        self,
        id: int,
        status: PaymentStatus,
        *,
        decided_at: datetime,
        reason: str | None,
    ) -> CardPaymentModel | None: ...


class ICardPaymentFilterReader(Protocol):
    async def get_options(self) -> PaymentOptions: ...
