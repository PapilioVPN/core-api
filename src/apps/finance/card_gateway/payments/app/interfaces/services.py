"""Hosted payment status, notification records and confirmation."""

from typing import Protocol

from src.apps.finance.card_gateway.payments.domain.models.db import (
    PaymentModel,
)
from src.apps.finance.card_gateway.payments.domain.models.detail import (
    PaymentDetails,
)

from ...domain.dtos.paid import PaidDelivery, PaidTransfer


class IPaymentService(Protocol):
    async def get_by_id(self, id: int) -> PaymentDetails: ...

    async def confirm(
        self, gateway_id: int, transfer: PaidTransfer
    ) -> PaymentModel | None: ...


class IDeliveryService(Protocol):
    async def record(self, delivery: PaidDelivery) -> int | None: ...
