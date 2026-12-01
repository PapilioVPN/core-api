"""Authenticated storage encryption for Variza account credentials."""

from typing import Protocol

from pydantic import JsonValue, SecretStr

from src.apps.finance.card_gateway.gateways.domain.enums.kind import (
    GatewayKind,
)
from src.apps.finance.card_gateway.gateways.domain.models.db import (
    ConfigModel,
    GatewayModel,
)

from ...domain.dtos.configs import VarizaConfig, VarizaLinkConfig


class IGatewayConfigCodec(Protocol):
    def seal(self, data: VarizaConfig) -> dict[str, JsonValue] | None: ...

    def open_link(
        self, config: dict[str, JsonValue]
    ) -> VarizaLinkConfig | None: ...

    def open_webhook(
        self, config: dict[str, JsonValue]
    ) -> SecretStr | None: ...


class IGatewayConfigService(Protocol):
    async def link(self, id: int) -> VarizaLinkConfig | None: ...

    async def webhook(self, id: int) -> SecretStr | None: ...


class IConfigService(Protocol):
    async def find(self, gateway_id: int) -> ConfigModel | None: ...

    async def find_active(self, gateway_id: int) -> ConfigModel | None: ...

    async def find_by_kind(self, kind: GatewayKind) -> ConfigModel | None: ...

    async def create(self, data: ConfigModel) -> ConfigModel: ...

    async def replace(
        self, gateway: GatewayModel, data: dict[str, JsonValue]
    ) -> ConfigModel: ...
