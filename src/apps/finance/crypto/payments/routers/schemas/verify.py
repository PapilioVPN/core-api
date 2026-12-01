"""Show the checked provider status and stored crypto payment."""

from datetime import datetime
from decimal import Decimal

from papilio.schemas.outputs import BaseOutput

from ...domain.enums.status import PaymentStatus


class PaymentOutput(BaseOutput):
    id: int
    gateway_id: int
    amount: int
    description: str
    quote_amount: Decimal
    quote_currency: str
    status: PaymentStatus
    invoice_ref: str | None
    payment_ref: str | None
    pay_url: str | None
    confirmed_at: datetime | None
    created_at: datetime
    updated_at: datetime


class VerifyOutput(BaseOutput):
    payment: PaymentOutput
    provider_status: str
