"""Catalog detail and its immutable sale definitions."""

from dataclasses import dataclass

from src.apps.shop.products.catalogs.domain.models.db import CatalogModel
from src.apps.shop.products.durations.domain.models.db import DurationModel
from src.apps.shop.products.volumes.domain.models.db import VolumeModel


@dataclass(frozen=True, slots=True)
class CatalogDetail:
    catalog: CatalogModel
    volume: VolumeModel | None
    duration: DurationModel | None
