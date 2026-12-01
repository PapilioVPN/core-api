"""Validate the requested manual payment decision."""

from papilio.errors.exceptions import ValidationException

from src.apps.finance.card_to_card.payments.domain.dtos.review import (
    CardPaymentReview,
)
from src.apps.finance.card_to_card.payments.domain.enums.status import (
    PaymentStatus,
)


class PaymentReviewValidator:
    @staticmethod
    def check(data: CardPaymentReview) -> None:
        """Allow a reason only when rejecting a payment."""
        if data.status is PaymentStatus.CONFIRMED and data.reason is not None:
            raise ValidationException(
                message="A reason is only allowed when rejecting a payment.",
                message_code="card_payment_reason_unexpected",
                loc=["reason"],
            )
