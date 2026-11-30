"""Seal provider credentials with the Papilio deployment key."""

from papilio.core.config import CryptoConfig
from papilio.security.crypto import encrypt
from pydantic import JsonValue

from src.apps.finance.crypto.gateways.domain.dtos.crud import GatewayConfig

_SAMPLE_KEY = "replace-with-private-encryption-key"


class GatewayConfigCodec:
    def __init__(self, crypto: CryptoConfig | None) -> None:
        key = crypto.encryption_key if crypto is not None else ""
        self.key = key if key.strip() not in {"", _SAMPLE_KEY} else None

    def seal(self, data: GatewayConfig) -> dict[str, JsonValue] | None:
        """Seal the configured API key and optional webhook secret.

        Args:
            data: Validated provider credentials.

        Returns:
            Ciphertexts by field, or None without a deployment key.
        """
        config: dict[str, JsonValue] | None = None
        if self.key is not None:
            config = {
                "api_key": encrypt(data.api_key.get_secret_value(), self.key)
            }
            if data.ipn_secret is not None:
                config["ipn_secret"] = encrypt(
                    data.ipn_secret.get_secret_value(), self.key
                )
        return config
