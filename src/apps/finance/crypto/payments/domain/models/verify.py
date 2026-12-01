"""Selected invoices and the actual results of checking them."""

from dataclasses import dataclass

from .db import PaymentModel
from .invoice import InvoiceStatusResult


@dataclass(frozen=True, slots=True)
class VerifyTarget:
    id: int
    gateway_id: int
    invoice_ref: str


@dataclass(frozen=True, slots=True)
class VerifyItem:
    id: int
    result: InvoiceStatusResult


@dataclass(frozen=True, slots=True)
class VerifyBatch:
    checked: tuple[VerifyItem, ...]
    confirmed: tuple[PaymentModel, ...]
