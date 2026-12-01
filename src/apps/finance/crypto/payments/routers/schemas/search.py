"""Variant-style filters and paging for Finance payment search."""

from typing import Annotated, Literal

from papilio.api.responses.meta import FilterMeta, PagerMeta, SortMeta
from papilio.schemas.outputs import BaseOutput
from papilio.types.enums import FilterType
from pydantic import Field

from ...domain.enums.status import PaymentStatus


class OptionOutput(BaseOutput):
    id: int | PaymentStatus
    label: str
    count: int


class TermOutput(FilterMeta[OptionOutput]):
    key: Literal["gateway_id", "status"]
    id: int | None = Field(default=None, exclude=True)
    type: FilterType = FilterType.CHECKBOX


class AmountOutput(BaseOutput):
    key: Literal["amount"] = "amount"
    title: str = "مبلغ (ریال)"
    type: Literal[FilterType.SLIDER] = FilterType.SLIDER
    minimum: int | None
    maximum: int | None


class TimeOutput(BaseOutput):
    key: Literal["created_at"] = "created_at"
    title: str = "زمان ثبت"
    type: Literal[FilterType.SLIDER] = FilterType.SLIDER
    minimum: float | None
    maximum: float | None


type FilterOutput = Annotated[
    TermOutput | AmountOutput | TimeOutput, Field(discriminator="key")
]


class PaymentMeta(BaseOutput):
    pager: PagerMeta
    filters: list[FilterOutput]
    sorts: SortMeta
