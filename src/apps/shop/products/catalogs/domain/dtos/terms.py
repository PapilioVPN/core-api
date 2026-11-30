"""Existing and inline terms accepted for a catalog offer."""

from papilio.types.aliases import IdType

from src.apps.shop.products.durations.domain.dtos.create import DurationCreate
from src.apps.shop.products.volumes.domain.dtos.volumes import VolumeCreate

VolumeRef = IdType | VolumeCreate | None
DurationRef = IdType | DurationCreate | None
