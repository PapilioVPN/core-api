"""Persistence operations for stored crypto payments."""

from datetime import datetime
from typing import Protocol

from src.apps.finance.crypto.payments.domain.dtos.confirm import (
    InvoiceConfirmation,
)
from src.apps.finance.crypto.payments.domain.models.db import PaymentModel
from src.apps.finance.crypto.payments.domain.models.invoice import (
    InvoiceResult,
)


class IPaymentRepository(Protocol):
    async def create(self, data: PaymentModel) -> PaymentModel: ...

    async def get_by_id(self, id: int) -> PaymentModel | None: ...

    async def find_by_invoice(
        self, gateway_id: int, invoice_ref: str
    ) -> PaymentModel | None: ...

    async def save_invoice(
        self, id: int, invoice: InvoiceResult
    ) -> PaymentModel | None: ...

    async def confirm(
        self, evidence: InvoiceConfirmation, *, confirmed_at: datetime
    ) -> PaymentModel | None: ...
