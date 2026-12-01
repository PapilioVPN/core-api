"""Storage contracts consumed by the gateway services."""

from collections.abc import Sequence
from typing import Protocol

from papilio.schemas.results import PagedType
from pydantic import JsonValue

from src.apps.finance.crypto.gateways.domain.dtos.crud import GatewayList
from src.apps.finance.crypto.gateways.domain.enums.kind import GatewayKind
from src.apps.finance.crypto.gateways.domain.models.db import (
    ConfigModel,
    GatewayModel,
)
from src.apps.finance.crypto.gateways.domain.models.search import (
    GatewayOptions,
)


class IGatewayRepository(Protocol):
    async def create(self, data: GatewayModel) -> GatewayModel: ...

    async def get_by_id(self, id: int) -> GatewayModel | None: ...

    async def find_by_kind(self, kind: GatewayKind) -> GatewayModel | None: ...

    async def list(
        self, query: GatewayList, *, offset: int
    ) -> PagedType[GatewayModel]: ...

    async def update_by_id(
        self, id: int, changes: dict[str, JsonValue]
    ) -> GatewayModel | None: ...


class IConfigRepository(Protocol):
    async def create(self, data: ConfigModel) -> ConfigModel: ...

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

    async def replace(
        self, gateway_id: int, data: dict[str, JsonValue]
    ) -> ConfigModel | None: ...


class IGatewayFilterReader(Protocol):
    async def get_options(self, q: str | None) -> GatewayOptions: ...
