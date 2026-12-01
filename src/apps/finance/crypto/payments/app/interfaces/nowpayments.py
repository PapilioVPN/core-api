"""Contracts for the NOWPayments invoice operation."""

from typing import Protocol

from src.apps.finance.crypto.payments.domain.dtos.invoice import (
    InvoiceCreate,
)
from src.apps.finance.crypto.payments.domain.models.db import PaymentModel
from src.apps.finance.crypto.payments.domain.models.invoice import (
    InvoiceRequest,
    InvoiceResult,
)


class INowPaymentsClient(Protocol):
    async def create(self, request: InvoiceRequest) -> InvoiceResult: ...


class INowPaymentsInvoiceService(Protocol):
    async def create(self, data: InvoiceCreate) -> PaymentModel: ...
