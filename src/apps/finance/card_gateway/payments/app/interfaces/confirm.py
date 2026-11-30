"""Confirmation command for authenticated provider notifications."""

from typing import Protocol

from src.apps.finance.card_gateway.payments.domain.models.db import (
    PaymentModel,
)

from ...domain.dtos.paid import PaidDelivery


class IConfirmPaymentService(Protocol):
    async def confirm(self, delivery: PaidDelivery) -> PaymentModel | None: ...
