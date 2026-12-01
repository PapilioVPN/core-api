"""Contract for confirming a payment from authenticated provider evidence."""

from typing import Protocol

from ...domain.dtos.confirm import InvoiceConfirmation
from ...domain.models.db import PaymentModel


class IConfirmPaymentService(Protocol):
    async def confirm(
        self, evidence: InvoiceConfirmation
    ) -> PaymentModel | None: ...

    async def confirm_many(
        self, evidence: tuple[InvoiceConfirmation, ...]
    ) -> tuple[PaymentModel, ...]: ...
