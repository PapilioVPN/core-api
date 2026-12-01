"""Contracts for the NOWPayments invoice operation."""

from typing import Protocol

from pydantic import SecretStr

from src.apps.finance.crypto.payments.domain.dtos.invoice import (
    InvoiceCreate,
)
from src.apps.finance.crypto.payments.domain.models.db import PaymentModel
from src.apps.finance.crypto.payments.domain.models.invoice import (
    InvoiceRequest,
    InvoiceResult,
)
from src.apps.finance.crypto.payments.domain.models.nowpayments import (
    StatusResult,
    VerifyResult,
)

from ...domain.dtos.nowpayments import VerifyPayment


class INowPaymentsClient(Protocol):
    async def create(self, request: InvoiceRequest) -> InvoiceResult: ...

    async def find_status(
        self, gateway_id: int, reference: str, api_key: SecretStr
    ) -> StatusResult | None: ...


class INowPaymentsInvoiceService(Protocol):
    async def create(self, data: InvoiceCreate) -> PaymentModel: ...


class INowPaymentsVerifyService(Protocol):
    async def verify(self, id: int, reference: str) -> VerifyResult: ...


class IVerificationRequestService(Protocol):
    async def request(self, id: int, data: VerifyPayment) -> PaymentModel: ...
