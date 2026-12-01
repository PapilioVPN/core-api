"""Authenticated settlement evidence accepted by payments."""

from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True, slots=True)
class InvoiceConfirmation:
    gateway_id: int
    invoice_ref: str
    payment_ref: str
    quote_amount: Decimal
    quote_currency: str
