"""Own the record operations for crypto payments."""

from decimal import Decimal

from papilio.infra.db.tools.decorators import transactional
from papilio.tools.checks import IDChecks

from src.apps.finance.crypto.payments.app.interfaces.repositories import (
    IPaymentRepository,
)
from src.apps.finance.crypto.payments.domain.models.db import PaymentModel


class PaymentService(IDChecks[PaymentModel]):
    entity = "CryptoPayment"

    def __init__(self, repo: IPaymentRepository) -> None:
        self.repo = repo

    @transactional
    async def create(
        self,
        *,
        gateway_id: int,
        amount: int,
        quote_amount: Decimal,
        quote_currency: str,
        description: str,
    ) -> PaymentModel:
        """Store the prepared terms before a gateway issues the invoice.

        Args:
            gateway_id: Validated identity of the selected gateway.
            amount: Payment amount in whole rials.
            quote_amount: Exact amount in the quoted currency.
            quote_currency: Currency of the quote.
            description: Payment description.

        Returns:
            The stored payment in the issuing state, with its assigned ID.
        """
        payment = await self.repo.create(
            PaymentModel(
                gateway_id=gateway_id,
                amount=amount,
                quote_amount=quote_amount,
                quote_currency=quote_currency,
                description=description,
            )
        )
        return payment

    async def get_by_id(self, id: int) -> PaymentModel:
        """Read a stored payment by internal identity.

        Args:
            id: Internal payment identity.

        Returns:
            The stored payment.

        Raises:
            NotFoundException: The payment does not exist.
        """
        payment = await self.repo.get_by_id(id)
        payment = self._check_for_id_existence(id, payment)
        return payment

    async def find_by_invoice(
        self, gateway_id: int, invoice_ref: str
    ) -> PaymentModel | None:
        """Find a payment by its original invoice reference.

        Args:
            gateway_id: Identity of the gateway that issued the invoice.
            invoice_ref: Invoice reference returned by that gateway.

        Returns:
            The stored payment or None when no invoice matches.
        """
        payment = await self.repo.find_by_invoice(gateway_id, invoice_ref)
        return payment
