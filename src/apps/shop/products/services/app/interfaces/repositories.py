"""PostgreSQL contracts consumed by the application services."""

from collections.abc import Mapping, Sequence
from typing import Protocol

from papilio.schemas.results import PagedType

from src.apps.shop.products.services.domain.models.db import ServiceModel
from src.apps.shop.products.services.domain.models.public import PublicService


class IServiceRepository(Protocol):
    async def create(self, data: ServiceModel) -> ServiceModel: ...

    async def get_by_id(self, id: int) -> ServiceModel | None: ...

    async def get_by_ids(
        self, ids: Sequence[int]
    ) -> Sequence[ServiceModel]: ...

    async def list(
        self,
        *,
        limit: int,
        offset: int = 0,
        q: str | None = None,
        is_active: bool | None = None,
    ) -> PagedType[ServiceModel]: ...

    async def remove_by_id(self, id: int) -> ServiceModel | None: ...

    async def update_by_id(
        self, id: int, changes: Mapping[str, object]
    ) -> ServiceModel | None: ...


class IPublicServiceReader(Protocol):
    async def search(
        self, *, q: str | None, limit: int, offset: int
    ) -> PagedType[PublicService]: ...
