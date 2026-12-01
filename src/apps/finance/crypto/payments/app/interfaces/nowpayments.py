"""Contracts for the NOWPayments invoice operation."""

from typing import Protocol

from src.apps.finance.crypto.payments.domain.dtos.invoice import (
    NowPaymentsInvoiceCreate,
)
from src.apps.finance.crypto.payments.domain.models.db import PaymentModel
from src.apps.finance.crypto.payments.domain.models.invoice import (
    InvoiceResult,
    NowPaymentsInvoiceRequest,
)


class INowPaymentsClient(Protocol):
    async def create(
        self, request: NowPaymentsInvoiceRequest
    ) -> InvoiceResult: ...


class INowPaymentsInvoiceService(Protocol):
    async def create(self, data: NowPaymentsInvoiceCreate) -> PaymentModel: ...
