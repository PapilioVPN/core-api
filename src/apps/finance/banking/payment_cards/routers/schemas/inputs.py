"""Bind checksum validation to the card number in HTTP requests."""

from pydantic_core import MISSING

from src.apps.finance.banking.payment_cards.domain.dtos.crud import (
    CardCreate,
    CardUpdate,
)

from .types import CheckedCardNumber


class CardCreateInput(CardCreate):
    card_number: CheckedCardNumber


class CardUpdateInput(CardUpdate):
    card_number: CheckedCardNumber | MISSING = MISSING
