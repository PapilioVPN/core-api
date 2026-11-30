"""Configure a service's custom volume sales."""

from typing import Protocol

from src.apps.shop.products.volume_ranges.domain.dtos.ranges import RangeWrite
from src.apps.shop.products.volume_ranges.domain.models.db import (
    VolumeRangeModel,
)


class IRangeCreateService(Protocol):
    async def create(
        self, service_id: int, data: RangeWrite
    ) -> VolumeRangeModel: ...


class IRangeReplaceService(Protocol):
    async def replace(
        self, service_id: int, id: int, data: RangeWrite
    ) -> VolumeRangeModel: ...
