"""Variant-style metadata for audit history search."""

from datetime import timedelta
from typing import Annotated, Literal, Self

from papilio.api.responses.meta import FilterMeta, PagerMeta, SortMeta
from papilio.schemas.outputs import BaseOutput
from papilio.types.enums import FilterType
from pydantic import Field

from src.apps.core.access.audit.domain.dtos.search import AuditSearch
from src.apps.core.access.audit.domain.enums.actions import AuditAction
from src.apps.core.access.audit.domain.enums.sorts import AuditSortBy
from src.apps.core.access.audit.domain.models.search import AuditSearchResult


class OptionOutput(BaseOutput):
    id: int | AuditAction
    label: str
    count: int


class TermOutput(FilterMeta[OptionOutput]):
    key: Literal["actor_id", "action"]
    id: int | None = Field(default=None, exclude=True)
    type: FilterType = FilterType.CHECKBOX


class TimeOutput(BaseOutput):
    key: Literal["created_at"] = "created_at"
    title: str = "زمان ثبت"
    type: Literal[FilterType.SLIDER] = FilterType.SLIDER
    minimum: float | None
    maximum: float | None


type FilterOutput = Annotated[
    TermOutput | TimeOutput, Field(discriminator="key")
]


class AuditMeta(BaseOutput):
    pager: PagerMeta
    filters: list[FilterOutput]
    sorts: SortMeta

    @classmethod
    def from_result(
        cls, query: AuditSearch, result: AuditSearchResult
    ) -> Self:
        """Build paging, counted choices and the exclusive UTC time bound."""
        options = result.options
        upper = (
            options.last + timedelta(microseconds=1)
            if options.last is not None
            else None
        )
        return cls(
            pager=PagerMeta.from_total(
                query.page, query.per_page, result.page.total_items
            ),
            filters=[
                TermOutput(
                    key="actor_id",
                    title="ادمین",
                    options=[
                        OptionOutput(id=id, label=f"#{id}", count=count)
                        for id, count in options.actors.items()
                    ],
                ),
                TermOutput(
                    key="action",
                    title="عملیات",
                    options=[
                        OptionOutput(id=action, label=action.fa, count=count)
                        for action, count in options.actions.items()
                    ],
                ),
                TimeOutput(
                    minimum=(
                        options.first.timestamp()
                        if options.first is not None
                        else None
                    ),
                    maximum=upper.timestamp() if upper is not None else None,
                ),
            ],
            sorts=SortMeta.of(AuditSortBy),
        )
