"""Protection for the API key stored on a node record."""

from typing import Protocol

from pydantic import SecretStr


class INodeKeyCipher(Protocol):
    async def seal(self, value: SecretStr) -> str | None: ...

    async def open(self, ciphertext: str | None) -> SecretStr | None: ...
