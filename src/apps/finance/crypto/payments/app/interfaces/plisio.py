"""Contracts for the Plisio invoice operation."""

from typing import Protocol

from src.apps.finance.crypto.payments.domain.dtos.invoice import InvoiceCreate
from src.apps.finance.crypto.payments.domain.models.db import PaymentModel
from src.apps.finance.crypto.payments.domain.models.invoice import (
    InvoiceRequest,
    InvoiceResult,
    InvoiceStatusRequest,
    InvoiceStatusResult,
)


class IPlisioClient(Protocol):
    async def create(self, request: InvoiceRequest) -> InvoiceResult: ...

    async def check(
        self, request: InvoiceStatusRequest
    ) -> InvoiceStatusResult: ...


class IPlisioInvoiceService(Protocol):
    async def create(self, data: InvoiceCreate) -> PaymentModel: ...
