"""Validate the selected payment search bounds."""

from papilio.errors.exceptions import ValidationException

from ...domain.dtos.search import PaymentSearch


class PaymentSearchValidator:
    @staticmethod
    def ranges(data: PaymentSearch) -> None:
        """Check inclusive amount bounds and the exclusive time upper bound."""
        if (
            data.min_amount is not None
            and data.max_amount is not None
            and data.max_amount < data.min_amount
        ):
            raise ValidationException(
                message="Maximum amount must be at least the minimum amount.",
                message_code="invalid_crypto_payment_amount_range",
                loc=["max_amount"],
            )
        if (
            data.since is not None
            and data.until is not None
            and data.until <= data.since
        ):
            raise ValidationException(
                message="Until must be after since.",
                message_code="invalid_crypto_payment_time_range",
                loc=["until"],
            )
