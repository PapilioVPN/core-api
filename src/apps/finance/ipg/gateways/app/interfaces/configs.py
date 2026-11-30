"""Protect merchant credentials before handing them to the record service."""

from typing import Protocol

from pydantic import JsonValue, SecretStr

from src.apps.finance.ipg.gateways.domain.enums.kind import GatewayKind
from src.apps.finance.ipg.gateways.domain.models.configs import Merchant
from src.apps.finance.ipg.gateways.domain.models.db import ConfigModel

from ...domain.dtos.configs import GatewayConfig


class IGatewayConfigCodec(Protocol):
    def seal(self, data: GatewayConfig) -> dict[str, JsonValue] | None: ...

    def open(self, config: dict[str, JsonValue]) -> SecretStr | None: ...


class IGatewayConfigService(Protocol):
    async def merchant(self, kind: GatewayKind) -> Merchant | None: ...


class IConfigService(Protocol):
    async def find(self, key: GatewayKind) -> ConfigModel | None: ...

    async def create(self, data: ConfigModel) -> ConfigModel: ...

    async def replace(
        self, key: GatewayKind, data: dict[str, JsonValue]
    ) -> ConfigModel: ...
