"""Status observations and verification results for NOWPayments."""

from dataclasses import dataclass
from decimal import Decimal

from ..dtos.confirm import InvoiceConfirmation
from ..enums.verification import VerifyStatus
from .db import PaymentModel


@dataclass(frozen=True, slots=True)
class StatusResult:
    provider_status: str | None = None
    evidence: InvoiceConfirmation | None = None
    pay_amount: Decimal | None = None
    actually_paid: Decimal | None = None


@dataclass(frozen=True, slots=True)
class CheckResult:
    status: VerifyStatus
    provider_status: str | None = None
    confirmation: InvoiceConfirmation | None = None


@dataclass(frozen=True, slots=True)
class VerifyResult:
    payment: PaymentModel
    status: VerifyStatus
    provider_status: str | None = None
