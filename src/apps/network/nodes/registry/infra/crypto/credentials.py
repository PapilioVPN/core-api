"""Encrypt the management key using the native deployment key."""

from papilio.core.config import CryptoConfig
from papilio.security.crypto import encrypt
from pydantic import SecretStr

from src.shared.utils.asyncio.threads import ThreadRunner


class NodeKeyCipher:
    def __init__(
        self, crypto: CryptoConfig | None, threads: ThreadRunner
    ) -> None:
        key = crypto.encryption_key if crypto is not None else ""
        self.key = (
            key
            if key.strip() not in {"", "replace-with-private-encryption-key"}
            else None
        )
        self.threads = threads

    async def seal(self, value: SecretStr) -> str | None:
        """Encrypt a key when deployment encryption is configured."""
        key = self.key
        return (
            await self.threads.run(encrypt, value.get_secret_value(), key)
            if key is not None
            else None
        )
