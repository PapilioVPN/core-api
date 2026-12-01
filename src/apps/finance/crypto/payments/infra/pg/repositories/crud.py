"""Persist crypto payments and read scoped provider invoice references."""

from datetime import datetime

from papilio.infra.db.repositories.backends.postgresql import (
    PGPersistenceRepository,
)
from sqlalchemy import func, update
from sqlmodel import col

from src.apps.finance.crypto.payments.domain.dtos.confirm import (
    InvoiceConfirmation,
)
from src.apps.finance.crypto.payments.domain.enums.status import PaymentStatus
from src.apps.finance.crypto.payments.domain.models.db import PaymentModel
from src.apps.finance.crypto.payments.domain.models.invoice import (
    InvoiceResult,
)

from ..tables import CryptoPaymentTable


class PaymentRepository(PGPersistenceRepository[PaymentModel]):
    table = CryptoPaymentTable

    async def find_by_invoice(
        self, gateway_id: int, invoice_ref: str
    ) -> PaymentModel | None:
        """Find an invoice within the issuing gateway account.

        Args:
            gateway_id: Identity of the gateway that issued the invoice.
            invoice_ref: Exact invoice reference from that gateway.

        Returns:
            The matching payment or None when the invoice is absent.
        """
        table = self.table
        payment = await self.get_one(
            col(table.gateway_id) == gateway_id,
            col(table.invoice_ref) == invoice_ref,
        )
        return payment

    async def save_invoice(
        self, id: int, invoice: InvoiceResult
    ) -> PaymentModel | None:
        """Persist the issuance outcome only on an issuing payment.

        Args:
            id: Stored payment identity.
            invoice: Provider status, invoice reference and checkout URL.

        Returns:
            The updated payment, or None when no issuing payment matches.
        """
        table = self.table
        stmt = (
            update(table)
            .where(
                col(table.id) == id,
                col(table.status) == PaymentStatus.ISSUING,
            )
            .values(
                status=invoice.status,
                invoice_ref=invoice.invoice_ref,
                pay_url=invoice.url,
            )
            .returning(table)
            .execution_options(
                populate_existing=True, synchronize_session=False
            )
        )
        result = await self.uow.execute(stmt)
        payment = result.scalar_one_or_none()
        return payment

    async def confirm(
        self, evidence: InvoiceConfirmation, *, confirmed_at: datetime
    ) -> PaymentModel | None:
        """Confirm the pending invoice matching the signed quote.

        Args:
            evidence: Authenticated provider invoice and payment references.
            confirmed_at: UTC time when Core recorded the confirmation.

        Returns:
            The confirmed payment, or None if no pending invoice matched.
        """
        table = self.table
        stmt = (
            update(table)
            .where(
                col(table.gateway_id) == evidence.gateway_id,
                col(table.invoice_ref) == evidence.invoice_ref,
                col(table.status) == PaymentStatus.PENDING,
                col(table.quote_amount) == evidence.quote_amount,
                func.lower(col(table.quote_currency))
                == evidence.quote_currency.lower(),
            )
            .values(
                status=PaymentStatus.CONFIRMED,
                payment_ref=evidence.payment_ref,
                confirmed_at=confirmed_at,
            )
            .returning(table)
            .execution_options(
                populate_existing=True, synchronize_session=False
            )
        )
        result = await self.uow.execute(stmt)
        payment = result.scalar_one_or_none()
        return payment
