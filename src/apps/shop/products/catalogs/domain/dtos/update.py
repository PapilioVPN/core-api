"""Profile and term changes for existing catalog offers."""

from papilio.schemas.inputs import BaseDTO
from papilio.types.aliases import IntType, MStrType
from pydantic_core import MISSING

from src.apps.shop.products.catalogs.domain.dtos.terms import (
    DurationRef,
    VolumeRef,
)
from src.apps.shop.products.catalogs.domain.dtos.types import Price
from src.apps.shop.products.catalogs.domain.enums.status import CatalogStatus


class CatalogProfile(BaseDTO):
    title: MStrType | MISSING = MISSING
    price: Price | MISSING = MISSING
    priority: IntType | MISSING = MISSING
    status: CatalogStatus | MISSING = MISSING


class CatalogUpdate(CatalogProfile):
    volume: VolumeRef | MISSING = MISSING
    duration: DurationRef | MISSING = MISSING


class CatalogPatch(CatalogProfile):
    volume_id: int | None | MISSING = MISSING
    duration_id: int | None | MISSING = MISSING
