"""Validated settings and list inputs for a service's volume ranges."""

from papilio.schemas.inputs import BaseDTO
from papilio.types.aliases import PageType, PerPageType

from src.apps.shop.products.volume_ranges.domain.dtos.types import (
    DayType,
    RateType,
    VolumeInput,
    VolumeType,
)


class RangeWrite(BaseDTO):
    min_bytes: VolumeInput
    max_bytes: VolumeInput
    step_bytes: VolumeInput
    price_per_gib: RateType
    min_days: DayType | None = None
    max_days: DayType | None = None
    step_days: DayType | None = None
    is_active: bool = True


class RangeList(BaseDTO):
    volume_bytes: VolumeType | None = None
    page: PageType = 1
    per_page: PerPageType = 20
