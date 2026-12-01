"""Seal provider credentials with the Papilio deployment key."""

from papilio.core.config import CryptoConfig
from papilio.security.crypto import decrypt, encrypt
from pydantic import JsonValue, SecretStr, TypeAdapter

from src.apps.finance.crypto.gateways.domain.dtos.crud import GatewayConfig

_SAMPLE_KEY = "replace-with-private-encryption-key"
_CIPHERTEXT = TypeAdapter(str)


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

    def open(self, config: dict[str, JsonValue]) -> SecretStr | None:
        """Recover the API key from the encrypted gateway configuration.

        Args:
            config: Stored provider settings.

        Returns:
            The API key or None when the ciphertext is missing or unreadable.
        """
        api_key = self._open(config, "api_key")
        return api_key

    def open_webhook(self, config: dict[str, JsonValue]) -> SecretStr | None:
        """Recover the signing secret from the stored provider settings."""
        secret = self._open(config, "ipn_secret")
        return secret

    def _open(
        self, config: dict[str, JsonValue], field: str
    ) -> SecretStr | None:
        secret = None
        if self.key is not None:
            try:
                token = _CIPHERTEXT.validate_python(
                    config.get(field), strict=True
                )
                value = decrypt(token, self.key)
                if value:
                    secret = SecretStr(value)
            except ValueError:
                pass
        return secret
