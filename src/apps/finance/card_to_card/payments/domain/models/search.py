"""Panel payment page and observed filter choices."""

from dataclasses import dataclass

from papilio.schemas.results import PagedType

from src.apps.finance.card_to_card.payments.domain.enums.mode import (
    PaymentMode,
)
from src.apps.finance.card_to_card.payments.domain.enums.status import (
    PaymentStatus,
)
from src.apps.finance.card_to_card.payments.domain.models.db import (
    CardPaymentModel,
)


@dataclass(frozen=True, slots=True)
class CardOption:
    id: int
    label: str
    count: int


@dataclass(frozen=True, slots=True)
class PaymentOptions:
    cards: tuple[CardOption, ...]
    statuses: dict[PaymentStatus, int]
    modes: dict[PaymentMode, int]


@dataclass(frozen=True, slots=True)
class CardPaymentSearchResult:
    page: PagedType[CardPaymentModel]
    options: PaymentOptions
