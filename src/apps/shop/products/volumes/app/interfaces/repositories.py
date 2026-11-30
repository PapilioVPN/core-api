"""PostgreSQL contracts consumed by the application services."""

from collections.abc import Sequence
from typing import Protocol

from papilio.schemas.results import PagedType

from src.apps.shop.products.volumes.domain.models.db import VolumeModel


class IVolumeRepository(Protocol):
    async def find_by_size(self, size_bytes: int) -> VolumeModel | None: ...

    async def get_by_id(self, id: int) -> VolumeModel | None: ...

    async def get_by_ids(
        self, ids: Sequence[int]
    ) -> Sequence[VolumeModel]: ...

    async def insert(self, data: VolumeModel) -> VolumeModel | None: ...

    async def list(
        self, *, limit: int, offset: int = 0, size_bytes: int | None = None
    ) -> PagedType[VolumeModel]: ...
