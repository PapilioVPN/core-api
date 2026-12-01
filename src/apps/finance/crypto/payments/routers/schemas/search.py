"""Variant-style filters and paging for Finance payment search."""

from datetime import timedelta
from typing import Annotated, Literal

from papilio.api.responses.meta import FilterMeta, PagerMeta, SortMeta
from papilio.schemas.outputs import BaseOutput
from papilio.types.enums import FilterType
from pydantic import Field

from ...domain.enums.status import PaymentStatus
from ...domain.models.search import PaymentOptions

_LABELS = {
    PaymentStatus.ISSUING: "در حال صدور",
    PaymentStatus.PENDING: "در انتظار پرداخت",
    PaymentStatus.CONFIRMED: "تأییدشده",
    PaymentStatus.REJECTED: "ردشده",
    PaymentStatus.EXPIRED: "منقضی‌شده",
    PaymentStatus.UNKNOWN: "نامشخص",
}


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


class PaymentFilters:
    @staticmethod
    def build(options: PaymentOptions) -> list[FilterOutput]:
        """Render options, inclusive rial bounds and UTC Unix-second bounds."""
        upper = (
            options.last + timedelta(microseconds=1) if options.last else None
        )
        return [
            TermOutput(
                key="gateway_id",
                title="درگاه",
                options=OptionOutput.from_objs(options.gateways),
            ),
            TermOutput(
                key="status",
                title="وضعیت",
                options=[
                    OptionOutput(id=status, label=_LABELS[status], count=count)
                    for status in PaymentStatus
                    if (count := options.statuses.get(status)) is not None
                ],
            ),
            AmountOutput(
                minimum=options.min_amount, maximum=options.max_amount
            ),
            TimeOutput(
                minimum=options.first.timestamp() if options.first else None,
                maximum=upper.timestamp() if upper else None,
            ),
        ]
