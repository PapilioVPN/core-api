"""Own the record operations for crypto payments."""

from decimal import Decimal

from papilio.errors.exceptions import ConflictException
from papilio.infra.db.tools.decorators import transactional
from papilio.tools.checks import IDChecks

from src.apps.finance.crypto.payments.app.interfaces.repositories import (
    IPaymentRepository,
)
from src.apps.finance.crypto.payments.domain.models.db import PaymentModel
from src.apps.finance.crypto.payments.domain.models.invoice import (
    InvoiceResult,
)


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

    @transactional
    async def save_invoice(
        self, id: int, invoice: InvoiceResult
    ) -> PaymentModel:
        """Record the invoice outcome on the payment that is issuing it.

        Args:
            id: Stored payment identity.
            invoice: Classified result of the single provider request.

        Returns:
            The updated payment.

        Raises:
            NotFoundException: The payment does not exist.
            ConflictException: Its issuance outcome has already been saved.
        """
        payment = await self.repo.save_invoice(id, invoice)
        if payment is None:
            await self.get_by_id(id)
            raise ConflictException(
                message="The invoice outcome has already been recorded.",
                message_code="crypto_invoice_already_recorded",
                unique_dict={"id": id},
            )
        return payment
