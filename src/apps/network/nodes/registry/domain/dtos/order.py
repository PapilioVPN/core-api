"""Set explicit display priorities for selected nodes."""

from typing import Annotated

from papilio.schemas.inputs import BaseDTO
from papilio.types.aliases import IdType
from pydantic import Field

from .types import SortPosition


class OrderItem(BaseDTO):
    id: Annotated[IdType, Field(strict=True)]
    sort_order: SortPosition | None


class NodeOrder(BaseDTO):
    items: list[OrderItem] = Field(min_length=1, max_length=100)
