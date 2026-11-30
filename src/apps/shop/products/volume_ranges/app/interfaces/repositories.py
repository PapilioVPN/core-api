"""PostgreSQL contracts consumed by the application services."""

from collections.abc import Mapping
from typing import Protocol

from papilio.schemas.results import PagedType

from src.apps.shop.products.volume_ranges.domain.models.db import (
    VolumeRangeModel,
)


class IVolumeRangeRepository(Protocol):
    async def create(self, data: VolumeRangeModel) -> VolumeRangeModel: ...

    async def get(
        self, service_id: int, id: int
    ) -> VolumeRangeModel | None: ...

    async def list(
        self,
        service_id: int,
        *,
        limit: int,
        offset: int,
        volume_bytes: int | None = None,
    ) -> PagedType[VolumeRangeModel]: ...

    async def remove_in_service(
        self, service_id: int, id: int
    ) -> VolumeRangeModel | None: ...

    async def replace(
        self, service_id: int, id: int, changes: Mapping[str, int | None]
    ) -> VolumeRangeModel | None: ...


class IPublicRangeReader(Protocol):
    async def list(
        self, service_id: int, *, limit: int, offset: int
    ) -> PagedType[VolumeRangeModel] | None: ...


class IQuoteReader(Protocol):
    async def find(
        self, service_id: int, volume_bytes: int
    ) -> VolumeRangeModel | None: ...
