"""Persist crypto payments and read scoped provider invoice references."""

from papilio.infra.db.repositories.backends.postgresql import (
    PGPersistenceRepository,
)
from sqlmodel import col

from src.apps.finance.crypto.payments.domain.models.db import PaymentModel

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
