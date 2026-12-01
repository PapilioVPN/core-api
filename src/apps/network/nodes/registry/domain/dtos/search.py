"""Filters and paging for the administrator's node list."""

from papilio.schemas.inputs import BaseDTO
from papilio.types.aliases import PageType, PerPageType, ValueType
from pydantic import Field


class NodeSearch(BaseDTO):
    page: PageType = 1
    per_page: PerPageType = 20
    q: ValueType | None = None
    is_enabled: list[bool] = Field(default_factory=list, max_length=2)
