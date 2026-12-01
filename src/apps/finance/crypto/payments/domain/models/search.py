"""Filter options for the Finance payment collection."""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime

from ..enums.status import PaymentStatus


@dataclass(frozen=True, slots=True)
class GatewayOption:
    id: int
    label: str
    count: int


@dataclass(frozen=True, slots=True)
class PaymentBounds:
    min_amount: int | None
    max_amount: int | None
    first: datetime | None
    last: datetime | None


@dataclass(frozen=True, slots=True)
class PaymentOptions:
    gateways: Sequence[GatewayOption]
    statuses: dict[PaymentStatus, int]
    bounds: PaymentBounds
