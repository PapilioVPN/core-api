"""Validate the destination number in authenticated hook payloads."""

from pydantic import Field

from src.apps.finance.banking.payment_cards.routers.schemas.types import (
    CheckedCardNumber,
)
from src.apps.finance.card_to_card.transfers.domain.dtos.transfers import (
    HookTransferCreate,
)


class HookTransferInput(HookTransferCreate):
    card_number: CheckedCardNumber | None = Field(default=None, repr=False)
