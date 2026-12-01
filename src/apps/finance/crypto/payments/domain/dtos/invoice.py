"""Prepared invoice terms supplied by a trusted caller."""

from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True, slots=True)
class InvoiceCreate:
    gateway_id: int
    amount: int
    quote_amount: Decimal
    quote_currency: str
    description: str
