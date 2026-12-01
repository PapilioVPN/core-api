"""Contracts for encrypted gateway credentials and configuration records."""

from typing import Protocol

from pydantic import JsonValue, SecretStr

from src.apps.finance.crypto.gateways.domain.dtos.crud import GatewayConfig
from src.apps.finance.crypto.gateways.domain.enums.kind import GatewayKind
from src.apps.finance.crypto.gateways.domain.models.db import ConfigModel


class IGatewayConfigCodec(Protocol):
    def seal(self, data: GatewayConfig) -> dict[str, JsonValue] | None: ...

    def open(self, config: dict[str, JsonValue]) -> SecretStr | None: ...


class IGatewayCredentialService(Protocol):
    async def get(self, gateway_id: int, kind: GatewayKind) -> SecretStr: ...


class IConfigService(Protocol):
    async def find(self, key: GatewayKind) -> ConfigModel | None: ...

    async def create(self, data: ConfigModel) -> ConfigModel: ...

    async def replace(
        self, key: GatewayKind, data: dict[str, JsonValue]
    ) -> ConfigModel: ...


class IGatewayConfigCache(Protocol):
    async def find(self, key: GatewayKind) -> ConfigModel | None: ...

    async def store(
        self, key: GatewayKind, record: ConfigModel, ttl: int
    ) -> None: ...

    async def forget(self, key: GatewayKind) -> None: ...


class ICacheOwner(Protocol):
    @property
    def cache(self) -> IGatewayConfigCache: ...
