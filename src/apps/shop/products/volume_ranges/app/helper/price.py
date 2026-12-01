"""Calculate a range quote in whole rials."""

from src.apps.shop.products.volume_ranges.domain.dtos.types import GIB


class RangePrice:
    @staticmethod
    def rials(volume_bytes: int, price_per_gib: int) -> int:
        """Multiply the whole-GiB volume by the rial rate per GiB."""
        return (volume_bytes // GIB) * price_per_gib
