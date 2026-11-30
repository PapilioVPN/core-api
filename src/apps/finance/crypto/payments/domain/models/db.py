"""Store the agreed amount and evidence for a crypto payment."""

from datetime import datetime
from decimal import Decimal

from papilio.infra.db.schema.entity import PersistenceEntity
from papilio.infra.db.schema.fields import (
    BigIntField,
    CharField,
    EnumField,
    ForeignKeyField,
    NumericField,
    TextField,
    TimestampField,
)

from src.apps.finance.crypto.payments.domain.enums.status import PaymentStatus


class PaymentModel(PersistenceEntity):
    """A payment in whole rials with its original gateway quote.

    The invoice reference identifies the issued invoice. The payment
    reference identifies the tracked attempt or the transaction that settled
    it, including a replacement invoice's transaction.
    """

    gateway_id: int = ForeignKeyField("tbl_crypto_gateways.id")
    amount: int = BigIntField()
    quote_amount: Decimal = NumericField()
    quote_currency: str = CharField(12)
    description: str = CharField(255)
    status: PaymentStatus = EnumField(
        PaymentStatus, length=16, default=PaymentStatus.ISSUING
    )
    invoice_ref: str | None = CharField(128, nullable=True, default=None)
    payment_ref: str | None = CharField(128, nullable=True, default=None)
    pay_url: str | None = TextField(nullable=True, default=None)
    confirmed_at: datetime | None = TimestampField(nullable=True, default=None)
