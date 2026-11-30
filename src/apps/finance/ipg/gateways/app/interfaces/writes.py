"""Panel write operations that prepare gateway credentials."""

from typing import Protocol

from src.apps.finance.ipg.gateways.domain.dtos.crud import GatewayCreate
from src.apps.finance.ipg.gateways.domain.models.db import GatewayModel

from ...domain.dtos.configs import GatewayConfig


class IGatewayCreateService(Protocol):
    async def create(self, data: GatewayCreate) -> GatewayModel: ...


class IReplaceGatewayConfigService(Protocol):
    async def replace(self, id: int, data: GatewayConfig) -> GatewayModel: ...
