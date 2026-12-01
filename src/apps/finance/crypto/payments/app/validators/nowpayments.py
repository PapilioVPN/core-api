"""Validate the selected invoice and its observed provider terms."""

from papilio.errors.exceptions import ConflictException, ValidationException

from ...domain.dtos.confirm import InvoiceConfirmation
from ...domain.enums.status import PaymentStatus
from ...domain.models.db import PaymentModel


class PaymentValidator:
    @staticmethod
    def invoice(payment: PaymentModel) -> None:
        """Require an issued payment that can be reconciled or replayed."""
        if payment.invoice_ref is None or payment.status not in (
            PaymentStatus.PENDING,
            PaymentStatus.CONFIRMED,
        ):
            raise ConflictException(
                message="The payment cannot be verified in its current state.",
                message_code="crypto_payment_not_verifiable",
                unique_dict={"id": payment.id},
            )

    @staticmethod
    def evidence(
        payment: PaymentModel,
        reference: str,
        evidence: InvoiceConfirmation | None,
    ) -> InvoiceConfirmation:
        """Require a match to the selected invoice and exact price."""
        if (
            evidence is None
            or evidence.payment_ref != reference
            or evidence.gateway_id != payment.gateway_id
            or evidence.invoice_ref != payment.invoice_ref
            or evidence.quote_amount != payment.quote_amount
            or evidence.quote_currency.lower()
            != payment.quote_currency.lower()
        ):
            raise ValidationException(
                message="The provider payment does not match this invoice.",
                message_code="nowpayments_payment_mismatch",
                loc=["payment_id"],
            )
        return evidence

    @staticmethod
    def confirmed(payment: PaymentModel, reference: str) -> None:
        """Require the verified reference if confirmation was applied."""
        if (
            payment.status is not PaymentStatus.CONFIRMED
            or payment.payment_ref != reference
        ):
            raise ConflictException(
                message="The payment no longer accepts this confirmation.",
                message_code="crypto_confirmation_conflict",
                unique_dict={"id": payment.id},
            )
