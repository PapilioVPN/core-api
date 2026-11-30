"""Initial selections for the catalog editor."""

from dataclasses import dataclass

from papilio.schemas.results import PagedType

from src.apps.shop.products.durations.domain.models.db import DurationModel
from src.apps.shop.products.services.domain.models.db import ServiceModel
from src.apps.shop.products.volumes.domain.models.db import VolumeModel


@dataclass(frozen=True, slots=True)
class CatalogForm:
    services: PagedType[ServiceModel]
    volumes: PagedType[VolumeModel]
    durations: PagedType[DurationModel]
