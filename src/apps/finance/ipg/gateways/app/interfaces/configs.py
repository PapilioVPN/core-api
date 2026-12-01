"""Protect merchant credentials before handing them to the record service."""

from typing import Protocol

from pydantic import JsonValue, SecretStr

from src.apps.finance.ipg.gateways.domain.enums.kind import GatewayKind
from src.apps.finance.ipg.gateways.domain.models.configs import Merchant
from src.apps.finance.ipg.gateways.domain.models.db import (
    ConfigModel,
    GatewayModel,
)

from ...domain.dtos.configs import GatewayConfig


class IGatewayConfigCodec(Protocol):
    def seal(self, data: GatewayConfig) -> dict[str, JsonValue] | None: ...

    def open(self, config: dict[str, JsonValue]) -> SecretStr | None: ...


class IGatewayConfigService(Protocol):
    async def merchant(self, kind: GatewayKind) -> Merchant | None: ...


class IConfigService(Protocol):
    async def find(self, gateway_id: int) -> ConfigModel | None: ...

    async def find_by_kind(
        self, kind: GatewayKind, *, is_active: bool | None = None
    ) -> ConfigModel | None: ...

    async def create(self, data: ConfigModel) -> ConfigModel: ...

    async def replace(
        self, gateway: GatewayModel, data: dict[str, JsonValue]
    ) -> ConfigModel: ...
