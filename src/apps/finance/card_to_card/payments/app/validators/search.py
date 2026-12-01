"""Validate compatible time filters for card payment search."""

from datetime import datetime

from papilio.errors.exceptions import ValidationException


class CardPaymentSearchValidator:
    @staticmethod
    def time_range(since: datetime | None, until: datetime | None) -> None:
        """Require the exclusive upper bound to follow the lower bound."""
        if since is not None and until is not None and until <= since:
            raise ValidationException(
                message="Until must be after since",
                message_code="invalid_card_payment_range",
                loc=["until"],
            )
