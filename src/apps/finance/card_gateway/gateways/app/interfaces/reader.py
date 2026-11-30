"""Panel reads for the gateway configuration."""

from typing import Protocol

from src.apps.finance.card_gateway.gateways.domain.enums.kind import (
    GatewayKind,
)
from src.apps.finance.card_gateway.gateways.domain.models.db import ConfigModel


class IGatewayConfigReaderService(Protocol):
    async def get(self, kind: GatewayKind) -> ConfigModel: ...
