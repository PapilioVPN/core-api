"""PostgreSQL contracts consumed by the application services."""

from collections.abc import Mapping
from typing import Protocol

from papilio.schemas.results import PagedType
from pydantic import JsonValue

from src.apps.finance.ipg.gateways.domain.dtos.crud import GatewayList
from src.apps.finance.ipg.gateways.domain.enums.kind import GatewayKind
from src.apps.finance.ipg.gateways.domain.models.db import (
    ConfigModel,
    GatewayModel,
)


class IConfigRepository(Protocol):
    async def create(self, data: ConfigModel) -> ConfigModel: ...

    async def find(self, gateway_id: int) -> ConfigModel | None: ...

    async def find_by_kind(
        self, kind: GatewayKind, *, is_active: bool | None = None
    ) -> ConfigModel | None: ...

    async def replace(
        self, gateway_id: int, data: dict[str, JsonValue]
    ) -> ConfigModel | None: ...


class IGatewayRepository(Protocol):
    async def create(self, data: GatewayModel) -> GatewayModel: ...

    async def find_by_kind(self, kind: GatewayKind) -> GatewayModel | None: ...

    async def get_by_id(self, id: int) -> GatewayModel | None: ...

    async def list(
        self, query: GatewayList, *, offset: int
    ) -> PagedType[GatewayModel]: ...

    async def update_by_id(
        self, id: int, changes: Mapping[str, object]
    ) -> GatewayModel | None: ...
