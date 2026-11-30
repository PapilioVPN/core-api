"""PostgreSQL contracts consumed by the application services."""

from datetime import datetime
from typing import Protocol

from src.apps.finance.card_gateway.payments.domain.dtos.paid import (
    PaidTransfer,
)
from src.apps.finance.card_gateway.payments.domain.models.db import (
    DeliveryModel,
    PaymentModel,
)


class IPaymentRepository(Protocol):
    async def claim_link(
        self, id: int, *, requested_at: datetime
    ) -> PaymentModel | None: ...

    async def confirm(
        self,
        gateway_id: int,
        transfer: PaidTransfer,
        *,
        confirmed_at: datetime,
    ) -> PaymentModel | None: ...

    async def get_by_id(self, id: int) -> PaymentModel | None: ...

    async def release_link(self, id: int) -> PaymentModel | None: ...

    async def save_link(
        self, id: int, *, slug: str, pay_url: str, expires_at: datetime | None
    ) -> PaymentModel | None: ...


class IDeliveryRepository(Protocol):
    async def record(self, data: DeliveryModel) -> int | None: ...
