"""Protection for the API key written to a node record."""

from typing import Protocol

from pydantic import SecretStr


class INodeKeyCipher(Protocol):
    async def seal(self, value: SecretStr) -> str | None: ...
