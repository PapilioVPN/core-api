"""Input for creating a catalog offer."""

from papilio.schemas.inputs import BaseDTO
from papilio.types.aliases import IdType, IntType, MStrType

from src.apps.shop.products.catalogs.domain.dtos.price import Price
from src.apps.shop.products.catalogs.domain.dtos.terms import (
    DurationRef,
    VolumeRef,
)
from src.apps.shop.products.catalogs.domain.enums.status import CatalogStatus


class CatalogCreate(BaseDTO):
    service_id: IdType
    title: MStrType
    price: Price
    priority: IntType = 0
    status: CatalogStatus = CatalogStatus.DRAFT
    volume: VolumeRef = None
    duration: DurationRef = None
