"""Validate supported limits and credentials for a crypto gateway."""

from papilio.errors.exceptions import ValidationException

from src.apps.finance.crypto.gateways.domain.enums.kind import GatewayKind


class GatewayValidator:
    @staticmethod
    def limits(min_amount: int | None, max_amount: int | None) -> None:
        """Check that the configured upper bound covers the lower bound."""
        if (
            min_amount is not None
            and max_amount is not None
            and min_amount > max_amount
        ):
            raise ValidationException(
                message="Maximum amount must cover the minimum amount.",
                message_code="crypto_gateway_limits_invalid",
                loc=["max_amount"],
            )

    @staticmethod
    def ipn_secret(
        kind: GatewayKind, *, supplied: bool, loc: list[str]
    ) -> None:
        """Check that the selected provider accepts an IPN secret."""
        if kind is GatewayKind.PLISIO and supplied:
            raise ValidationException(
                message="The IPN secret is only supported for NOWPayments.",
                message_code="crypto_gateway_ipn_secret_unsupported",
                loc=loc,
            )
