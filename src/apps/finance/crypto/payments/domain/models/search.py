"""A crypto payment page and options over the same search text."""

from dataclasses import dataclass
from datetime import datetime

from papilio.schemas.results import PagedType

from ..enums.status import PaymentStatus
from .db import PaymentModel


@dataclass(frozen=True, slots=True)
class GatewayOption:
    id: int
    label: str
    count: int


@dataclass(frozen=True, slots=True)
class PaymentOptions:
    gateways: list[GatewayOption]
    statuses: dict[PaymentStatus, int]
    min_amount: int | None
    max_amount: int | None
    first: datetime | None
    last: datetime | None


@dataclass(frozen=True, slots=True)
class PaymentSearchResult:
    page: PagedType[PaymentModel]
    options: PaymentOptions
