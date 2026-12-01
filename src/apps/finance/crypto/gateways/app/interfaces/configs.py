"""Contracts for encrypted gateway credentials and configuration records."""

from collections.abc import Sequence
from typing import Protocol

from pydantic import JsonValue, SecretStr

from src.apps.finance.crypto.gateways.domain.dtos.crud import GatewayConfig
from src.apps.finance.crypto.gateways.domain.enums.kind import GatewayKind
from src.apps.finance.crypto.gateways.domain.models.db import (
    ConfigModel,
    GatewayModel,
)


class IGatewayConfigCodec(Protocol):
    def seal(self, data: GatewayConfig) -> dict[str, JsonValue] | None: ...

    def open(self, config: dict[str, JsonValue]) -> SecretStr | None: ...

    def open_webhook(
        self, config: dict[str, JsonValue]
    ) -> SecretStr | None: ...


class IGatewayCredentialService(Protocol):
    async def get(self, gateway_id: int, kind: GatewayKind) -> SecretStr: ...

    async def api_key(
        self, gateway_id: int, kind: GatewayKind
    ) -> SecretStr | None: ...

    async def api_keys(
        self, gateway_ids: set[int]
    ) -> dict[int, SecretStr]: ...

    async def webhook(
        self, gateway_id: int, kind: GatewayKind
    ) -> SecretStr | None: ...


class IConfigService(Protocol):
    async def find(self, gateway_id: int) -> ConfigModel | None: ...

    async def find_many(
        self, gateway_ids: set[int]
    ) -> Sequence[ConfigModel]: ...

    async def find_by_kind(self, kind: GatewayKind) -> ConfigModel | None: ...

    async def find_for_gateway(
        self,
        gateway_id: int,
        kind: GatewayKind,
        *,
        is_active: bool | None = None,
    ) -> ConfigModel | None: ...

    async def create(self, data: ConfigModel) -> ConfigModel: ...

    async def replace(
        self, gateway: GatewayModel, data: dict[str, JsonValue]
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
