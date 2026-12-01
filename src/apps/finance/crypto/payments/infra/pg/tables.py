"""Discover crypto payments through Papilio."""

from papilio.infra.db.table import BaseTable
from sqlalchemy import Index, UniqueConstraint, text

from src.apps.finance.crypto.payments.domain.models.db import PaymentModel


class CryptoPaymentTable(PaymentModel, BaseTable, table=True):
    __table_args__ = (
        UniqueConstraint(
            "gateway_id",
            "invoice_ref",
            name="uq_tbl_crypto_payments_gateway_id_invoice_ref",
        ),
        Index(
            "ix_tbl_crypto_payments_pending_check",
            "gateway_id",
            "updated_at",
            "id",
            postgresql_where=text(
                "status = 'pending' AND invoice_ref IS NOT NULL"
            ),
        ),
    )
