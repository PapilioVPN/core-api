"""Materialized invoice inputs and provider outcomes."""

from dataclasses import dataclass
from decimal import Decimal
from typing import Literal

from pydantic import SecretStr

from src.apps.finance.crypto.payments.domain.dtos.confirm import (
    InvoiceConfirmation,
)
from src.apps.finance.crypto.payments.domain.enums.status import PaymentStatus


@dataclass(frozen=True, slots=True)
class InvoiceRequest:
    payment_id: int
    quote_amount: Decimal
    quote_currency: str
    description: str
    api_key: SecretStr
    callback_url: str


@dataclass(frozen=True, slots=True)
class InvoiceResult:
    status: Literal[
        PaymentStatus.PENDING,
        PaymentStatus.REJECTED,
        PaymentStatus.UNKNOWN,
    ]
    invoice_ref: str | None = None
    url: str | None = None


@dataclass(frozen=True, slots=True)
class InvoiceStatusRequest:
    payment_id: int
    gateway_id: int
    invoice_ref: str
    api_key: SecretStr


@dataclass(frozen=True, slots=True)
class InvoiceStatusResult:
    status: PaymentStatus
    evidence: InvoiceConfirmation | None = None
