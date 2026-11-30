"""Search metadata for the gateway panel."""

from typing import Literal

from papilio.api.responses.meta import FilterMeta, PagerMeta
from papilio.schemas.outputs import BaseOutput
from papilio.types.enums import FilterType
from pydantic import Field

from src.apps.finance.crypto.gateways.domain.enums.kind import GatewayKind
from src.apps.finance.crypto.gateways.domain.models.search import (
    GatewayOptions,
)

_LABELS = {
    GatewayKind.NOWPAYMENTS: "NOWPayments",
    GatewayKind.PLISIO: "Plisio",
}


class OptionOutput(BaseOutput):
    id: GatewayKind | bool
    label: str
    count: int


class TermOutput(FilterMeta[OptionOutput]):
    key: Literal["kind", "is_active"]
    id: int | None = Field(default=None, exclude=True)
    type: FilterType = FilterType.CHECKBOX


class GatewayMeta(BaseOutput):
    pager: PagerMeta
    filters: list[TermOutput]


def filters(options: GatewayOptions) -> list[TermOutput]:
    return [
        TermOutput(
            key="kind",
            title="نوع درگاه",
            options=[
                OptionOutput(id=kind, label=_LABELS[kind], count=count)
                for kind in GatewayKind
                if (count := options.kinds.get(kind)) is not None
            ],
        ),
        TermOutput(
            key="is_active",
            title="وضعیت فعالیت",
            type=FilterType.RADIO,
            options=[
                OptionOutput(
                    id=state, label="فعال" if state else "غیرفعال", count=count
                )
                for state in (True, False)
                if (count := options.states.get(state)) is not None
            ],
        ),
    ]
