"""Validate the steps, duration and prices of a sale range."""

from papilio.errors.exceptions import ValidationException
from papilio.types.constants import INT64_MAX

from src.apps.shop.products.volume_ranges.domain.dtos.ranges import RangeWrite
from src.apps.shop.products.volume_ranges.domain.dtos.types import MIN_PRICE

from ..helper.price import RangePrice


class RangeValidator:
    @staticmethod
    def check(data: RangeWrite) -> None:
        """Check that the steps can reach every configured price endpoint."""
        width = data.max_bytes - data.min_bytes
        if width < 0 or width % data.step_bytes:
            raise ValidationException(
                message="Maximum volume must be reachable in whole steps.",
                message_code="invalid_volume_bounds",
                loc=["max_bytes"],
            )
        RangeValidator._days(data.min_days, data.max_days, data.step_days)
        if (
            RangePrice.rials(data.min_bytes, data.price_per_gib) < MIN_PRICE
            or RangePrice.rials(data.max_bytes, data.price_per_gib) > INT64_MAX
        ):
            raise ValidationException(
                message="A selectable price falls outside the rial bounds.",
                message_code="invalid_range_price",
                loc=["price_per_gib"],
            )

    @staticmethod
    def _days(
        min_days: int | None, max_days: int | None, step_days: int | None
    ) -> None:
        """Require complete duration bounds and a reachable maximum."""
        if min_days is None and max_days is None and step_days is None:
            return
        if min_days is None or max_days is None or step_days is None:
            raise ValidationException(
                message=(
                    "Supply all duration bounds or leave all of them empty."
                ),
                message_code="incomplete_duration_bounds",
                loc=["min_days", "max_days", "step_days"],
            )
        width = max_days - min_days
        if width < 0 or width % step_days:
            raise ValidationException(
                message="Maximum duration must be reachable in whole steps.",
                message_code="invalid_duration_bounds",
                loc=["max_days"],
            )
