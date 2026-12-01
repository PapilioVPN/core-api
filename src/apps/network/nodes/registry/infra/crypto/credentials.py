"""Encrypt the management key using the native deployment key."""

from papilio.core.config import CryptoConfig
from papilio.security.crypto import decrypt, encrypt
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

    async def open(self, ciphertext: str | None) -> SecretStr | None:
        """Recover a stored key when it can be authenticated."""
        key = self.key
        value = None
        if key is not None and ciphertext is not None:
            try:
                plain = await self.threads.run(decrypt, ciphertext, key)
            except ValueError:
                pass
            else:
                if plain:
                    value = SecretStr(plain)
        return value
