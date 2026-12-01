"""Check the account and API key required for an outbound request."""

from papilio.errors.exceptions import ValidationException
from pydantic import SecretStr

from src.apps.finance.crypto.gateways.domain.models.db import ConfigModel


class CredentialValidator:
    @staticmethod
    def config(config: ConfigModel | None) -> ConfigModel:
        """Require a configuration for the selected active account."""
        if config is None:
            raise ValidationException(
                message="The selected gateway is unavailable.",
                message_code="crypto_gateway_unavailable",
                loc=["gateway_id"],
            )
        return config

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
