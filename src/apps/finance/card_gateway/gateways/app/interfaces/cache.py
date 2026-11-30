"""Cache the encrypted provider configurations."""

from typing import Protocol

from src.apps.finance.card_gateway.gateways.domain.enums.kind import (
    GatewayKind,
)
from src.apps.finance.card_gateway.gateways.domain.models.db import ConfigModel


class IGatewayConfigCache(Protocol):
    async def find(self, key: GatewayKind) -> ConfigModel | None: ...

    async def store(
        self, key: GatewayKind, record: ConfigModel, ttl: int
    ) -> None: ...

    async def forget(self, key: GatewayKind) -> None: ...


class ICacheOwner(Protocol):
    @property
    def cache(self) -> IGatewayConfigCache: ...
