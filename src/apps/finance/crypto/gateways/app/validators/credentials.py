"""Check the account and API key required for an outbound request."""

from papilio.errors.exceptions import ValidationException
from pydantic import SecretStr

from src.apps.finance.crypto.gateways.domain.enums.kind import GatewayKind
from src.apps.finance.crypto.gateways.domain.models.db import GatewayModel


class CredentialValidator:
    @staticmethod
    def gateway(gateway: GatewayModel, kind: GatewayKind) -> None:
        """Require an active account belonging to the expected provider."""
        if gateway.kind is not kind or not gateway.is_active:
            raise ValidationException(
                message="The selected gateway is unavailable.",
                message_code="crypto_gateway_unavailable",
                loc=["gateway_id"],
            )

    @staticmethod
    def key(key: SecretStr | None) -> SecretStr:
        """Require the configured API key before committing a payment."""
        if key is None:
            raise ValidationException(
                message="The gateway credentials are unavailable.",
                message_code="crypto_credentials_unavailable",
                loc=["gateway_id"],
            )
        return key
