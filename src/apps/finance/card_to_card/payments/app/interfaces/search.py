"""Panel payment list query."""

from typing import Protocol

from src.apps.finance.card_to_card.payments.domain.dtos.payments import (
    CardPaymentList,
)
from src.apps.finance.card_to_card.payments.domain.models.search import (
    CardPaymentSearchResult,
)


class ICardPaymentSearchService(Protocol):
    async def list(self, data: CardPaymentList) -> CardPaymentSearchResult: ...
