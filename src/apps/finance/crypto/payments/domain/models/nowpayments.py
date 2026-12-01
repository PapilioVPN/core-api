"""Observed provider state and the local payment shown in the panel."""

from dataclasses import dataclass

from ..dtos.confirm import InvoiceConfirmation
from ..enums.status import PaymentStatus
from .db import PaymentModel


@dataclass(frozen=True, slots=True)
class StatusResult:
    status: PaymentStatus = PaymentStatus.UNKNOWN
    provider_status: str | None = None
    evidence: InvoiceConfirmation | None = None


@dataclass(frozen=True, slots=True)
class VerifyResult:
    payment: PaymentModel
    provider_status: str | None
