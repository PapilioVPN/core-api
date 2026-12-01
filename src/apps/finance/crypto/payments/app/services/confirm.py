"""Record an authenticated payment confirmation and its event together."""

from papilio.infra.db.tools.decorators import transactional
from papilio.utils.dates import utc_now
from papilio_tasks.apps.outbox import OutboxWriter

from ...domain.dtos.confirm import InvoiceConfirmation
from ...domain.models.db import PaymentModel
from ...domain.models.events import PaymentConfirmed
from ...infra.broker.publishers import payment_confirmed
from ..interfaces.repositories import IPaymentRepository


class ConfirmPaymentService:
    def __init__(
        self, payments: IPaymentRepository, outbox: OutboxWriter
    ) -> None:
        self.payments = payments
        self.outbox = outbox

    @transactional
    async def confirm(
        self, evidence: InvoiceConfirmation
    ) -> PaymentModel | None:
        """Confirm the matching pending invoice and publish its identity.

        Args:
            evidence: Authenticated provider reference and original quote.

        Returns:
            The confirmed payment or None for a replay or unmatched invoice.
        """
        payment = await self.payments.confirm(evidence, confirmed_at=utc_now())
        if payment is not None:
            await self.outbox.append(
                payment_confirmed, PaymentConfirmed(payment_id=payment.id)
            )
        return payment

    @transactional
    async def confirm_many(
        self, evidence: tuple[InvoiceConfirmation, ...]
    ) -> tuple[PaymentModel, ...]:
        """Confirm the matched pending payments and queue their events.

        Args:
            evidence: Authenticated provider references and original quotes.

        Returns:
            Only the payments newly confirmed by this operation.
        """
        payments = ()
        if evidence:
            payments = await self.payments.confirm_many(
                evidence, confirmed_at=utc_now()
            )
            if payments:
                await self.outbox.append_batch(
                    payment_confirmed,
                    [
                        PaymentConfirmed(payment_id=item.id)
                        for item in payments
                    ],
                )
        return payments
