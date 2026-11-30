"""Metadata for the existing Finance payment list."""

from typing import Literal

from papilio.api.responses.meta import FilterMeta, PagerMeta
from papilio.schemas.outputs import BaseOutput
from papilio.types.enums import FilterType
from pydantic import Field

from src.apps.finance.card_to_card.payments.domain.enums.mode import (
    PaymentMode,
)
from src.apps.finance.card_to_card.payments.domain.enums.status import (
    PaymentStatus,
)
from src.apps.finance.card_to_card.payments.domain.models.search import (
    PaymentOptions,
)

_STATUS_LABELS = {
    PaymentStatus.PENDING: "در انتظار پرداخت",
    PaymentStatus.CONFIRMED: "تأییدشده",
    PaymentStatus.REJECTED: "ردشده",
}
_MODE_LABELS = {PaymentMode.MANUAL: "دستی", PaymentMode.AUTO: "خودکار"}


class OptionOutput(BaseOutput):
    id: int | PaymentMode | PaymentStatus
    label: str
    count: int


class TermOutput(FilterMeta[OptionOutput]):
    key: Literal["card_id", "status", "mode"]
    id: int | None = Field(default=None, exclude=True)
    type: FilterType = FilterType.CHECKBOX


class PaymentMeta(BaseOutput):
    pager: PagerMeta
    filters: list[TermOutput]


def filters(options: PaymentOptions) -> list[TermOutput]:
    """Render labelled choices for the three existing filters."""
    return [
        TermOutput(
            key="card_id",
            title="کارت مقصد",
            options=OptionOutput.from_objs(options.cards),
        ),
        TermOutput(
            key="status",
            title="وضعیت",
            options=[
                OptionOutput(
                    id=status, label=_STATUS_LABELS[status], count=count
                )
                for status in PaymentStatus
                if (count := options.statuses.get(status)) is not None
            ],
        ),
        TermOutput(
            key="mode",
            title="روش ثبت",
            options=[
                OptionOutput(id=mode, label=_MODE_LABELS[mode], count=count)
                for mode in PaymentMode
                if (count := options.modes.get(mode)) is not None
            ],
        ),
    ]
