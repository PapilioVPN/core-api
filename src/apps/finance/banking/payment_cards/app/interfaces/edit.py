"""Issuer-checked payment card writes for the administrator panel."""

from typing import Protocol

from src.apps.finance.banking.payment_cards.domain.dtos.crud import (
    CardCreate,
    CardUpdate,
)
from src.apps.finance.banking.payment_cards.domain.models.db import (
    PaymentCardModel,
)


class ICardCreateService(Protocol):
    async def create(self, data: CardCreate) -> PaymentCardModel: ...


class ICardUpdateService(Protocol):
    async def update(self, id: int, data: CardUpdate) -> PaymentCardModel: ...
