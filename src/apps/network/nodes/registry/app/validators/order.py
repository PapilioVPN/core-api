"""Validate one display priority per node before the batch write."""

from collections.abc import Sequence

from papilio.errors.exceptions import ValidationException

from ...domain.dtos.order import OrderItem


class OrderValidator:
    @staticmethod
    def positions(items: Sequence[OrderItem]) -> dict[int, int | None]:
        """Return unique priorities in request order."""
        positions: dict[int, int | None] = {}
        for index, item in enumerate(items):
            if item.id in positions:
                raise ValidationException(
                    message="Specify each node once.",
                    message_code="duplicate_node",
                    loc=["items", index, "id"],
                    input=item.id,
                )
            positions[item.id] = item.sort_order
        return positions
