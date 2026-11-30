"""Check or select eligible receiving cards."""

from typing import Protocol

from src.apps.finance.banking.payment_cards.domain.enums.mode import (
    PaymentMode,
)
from src.apps.finance.banking.payment_cards.domain.models.db import (
    PaymentCardModel,
)


class ICardPickReader(Protocol):
    async def available(self, mode: PaymentMode) -> bool:
        """Report whether a card can accept the requested payment mode."""
        ...

    async def pick(self, mode: PaymentMode) -> PaymentCardModel | None:
        """Return one eligible card or None when no card is configured."""
        ...
