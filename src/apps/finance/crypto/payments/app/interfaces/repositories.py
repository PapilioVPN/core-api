"""Persistence operations for stored crypto payments."""

from typing import Protocol

from src.apps.finance.crypto.payments.domain.models.db import PaymentModel


class IPaymentRepository(Protocol):
    async def create(self, data: PaymentModel) -> PaymentModel: ...

    async def get_by_id(self, id: int) -> PaymentModel | None: ...

    async def find_by_invoice(
        self, gateway_id: int, invoice_ref: str
    ) -> PaymentModel | None: ...
