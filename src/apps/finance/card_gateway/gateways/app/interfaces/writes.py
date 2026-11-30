"""Panel write operations that prepare gateway credentials."""

from typing import Protocol

from src.apps.finance.card_gateway.gateways.domain.dtos.crud import (
    GatewayCreate,
)
from src.apps.finance.card_gateway.gateways.domain.models.db import (
    GatewayModel,
)

from ...domain.dtos.configs import VarizaConfig


class IGatewayCreateService(Protocol):
    async def create(self, data: GatewayCreate) -> GatewayModel: ...


class IReplaceGatewayConfigService(Protocol):
    async def replace(self, id: int, data: VarizaConfig) -> GatewayModel: ...
