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
from src.apps.finance.crypto.payments.domain.models.verify import VerifyTarget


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

    async def confirm_many(
        self,
        evidence: tuple[InvoiceConfirmation, ...],
        *,
        confirmed_at: datetime,
    ) -> tuple[PaymentModel, ...]: ...


class IVerifyRepository(Protocol):
    async def claim(
        self, *, now: datetime, since: datetime, before: datetime, limit: int
    ) -> tuple[int, ...]: ...

    async def selected(self, ids: list[int]) -> tuple[VerifyTarget, ...]: ...
