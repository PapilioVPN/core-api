"""Validate the selected invoice and its observed provider terms."""

from papilio.errors.exceptions import ConflictException

from ...domain.enums.status import PaymentStatus
from ...domain.enums.verification import VerifyStatus
from ...domain.models.db import PaymentModel
from ...domain.models.nowpayments import CheckResult, StatusResult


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
    def check(
        payment: PaymentModel,
        reference: str,
        observation: StatusResult | None,
    ) -> CheckResult:
        """Check exact invoice terms and whether the full amount was paid."""
        result = CheckResult(VerifyStatus.NOT_FOUND)
        if observation is not None:
            status = observation.provider_status
            evidence = observation.evidence
            if status is None:
                result = CheckResult(VerifyStatus.UNAVAILABLE)
            elif (
                evidence is None
                or evidence.payment_ref != reference
                or evidence.gateway_id != payment.gateway_id
                or evidence.invoice_ref != payment.invoice_ref
                or evidence.quote_amount != payment.quote_amount
                or evidence.quote_currency.lower()
                != payment.quote_currency.lower()
            ):
                result = CheckResult(VerifyStatus.MISMATCH, status)
            elif status != "finished":
                result = CheckResult(VerifyStatus.OBSERVED, status)
            elif not PaymentValidator.is_paid(observation):
                result = CheckResult(VerifyStatus.INCOMPLETE, status)
            else:
                result = CheckResult(VerifyStatus.CONFIRMED, status, evidence)
        return result

    @staticmethod
    def is_paid(observation: StatusResult) -> bool:
        """Check that the reported received amount covers the crypto total."""
        return (
            observation.pay_amount is not None
            and observation.actually_paid is not None
            and observation.actually_paid >= observation.pay_amount
        )
