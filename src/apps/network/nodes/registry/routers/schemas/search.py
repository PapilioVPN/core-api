"""Panel paging and available filter options for registry search."""

from typing import Literal, Self

from papilio.api.responses.meta import FilterMeta, PagerMeta
from papilio.schemas.outputs import BaseOutput
from papilio.types.enums import FilterType
from pydantic import Field

from ...domain.dtos.search import NodeSearch
from ...domain.models.search import NodeSearchResult


class StateOption(BaseOutput):
    id: bool
    label: str
    count: int


class StateOutput(FilterMeta[StateOption]):
    key: Literal["is_enabled"] = "is_enabled"
    title: str | None = "وضعیت نود"
    id: int | None = Field(default=None, exclude=True)
    type: FilterType = FilterType.CHECKBOX


class NodeMeta(BaseOutput):
    pager: PagerMeta
    filters: list[StateOutput]

    @classmethod
    def from_result(cls, data: NodeSearch, result: NodeSearchResult) -> Self:
        """Build paging and filter options from registry counts."""
        return cls(
            pager=PagerMeta.from_total(
                data.page, data.per_page, result.page.total_items
            ),
            filters=[
                StateOutput(
                    options=[
                        StateOption(
                            id=enabled,
                            label="فعال" if enabled else "غیرفعال",
                            count=result.states[enabled],
                        )
                        for enabled in (True, False)
                        if enabled in result.states
                    ],
                )
            ],
        )
