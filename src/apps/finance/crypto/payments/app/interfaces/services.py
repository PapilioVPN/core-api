"""Internal operations for storing and reading crypto payments."""

from decimal import Decimal
from typing import Protocol

from src.apps.finance.crypto.payments.domain.models.db import PaymentModel
from src.apps.finance.crypto.payments.domain.models.invoice import (
    InvoiceResult,
)


class IPaymentService(Protocol):
    async def create(
        self,
        *,
        gateway_id: int,
        amount: int,
        quote_amount: Decimal,
        quote_currency: str,
        description: str,
    ) -> PaymentModel: ...

    async def get_by_id(self, id: int) -> PaymentModel: ...

    async def find_by_invoice(
        self, gateway_id: int, invoice_ref: str
    ) -> PaymentModel | None: ...

    async def save_invoice(
        self, id: int, invoice: InvoiceResult
    ) -> PaymentModel: ...
