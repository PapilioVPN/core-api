"""Validate card payment creation and panel filters."""

from typing import Annotated

from papilio.schemas.inputs import BaseDTO
from papilio.types.aliases import (
    IdType,
    MediaUrlType,
    PageType,
    PerPageType,
    RialType,
)
from pydantic import AwareDatetime, Field

from src.apps.finance.card_to_card.payments.domain.enums.mode import (
    PaymentMode,
)
from src.apps.finance.card_to_card.payments.domain.enums.status import (
    PaymentStatus,
)


class CardPaymentCreate(BaseDTO):
    card_id: Annotated[IdType, Field(strict=True)]
    amount: Annotated[RialType, Field(gt=0, strict=True)]
    receipt_url: MediaUrlType
    description: Annotated[str, Field(max_length=500)] | None = None


class AutoPaymentCreate(BaseDTO):
    card_id: Annotated[IdType, Field(strict=True)]
    amount: Annotated[RialType, Field(gt=0, strict=True)]


class CardPaymentList(BaseDTO):
    page: PageType = 1
    per_page: PerPageType = 20
    card_id: list[IdType] | None = Field(
        default=None, min_length=1, max_length=100
    )
    status: list[PaymentStatus] | None = Field(
        default=None, min_length=1, max_length=100
    )
    mode: list[PaymentMode] | None = Field(
        default=None, min_length=1, max_length=100
    )
    code: Annotated[str, Field(pattern=r"^[0-9]{3,5}$")] | None = None
    amount: Annotated[RialType, Field(gt=0)] | None = None
    payable_amount: Annotated[RialType, Field(gt=0)] | None = None
    transfer_id: IdType | None = None
    expired: bool | None = None
    since: AwareDatetime | None = None
    until: AwareDatetime | None = None
