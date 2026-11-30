"""Card payment creation, review and confirmation commands."""

from typing import Protocol

from src.apps.finance.card_to_card.payments.domain.dtos.payments import (
    AutoPaymentCreate,
    CardPaymentCreate,
)
from src.apps.finance.card_to_card.payments.domain.models.db import (
    CardPaymentModel,
)

from ...domain.dtos.review import CardPaymentReview


class IAutoPaymentService(Protocol):
    async def create(self, data: AutoPaymentCreate) -> CardPaymentModel: ...


class IManualPaymentService(Protocol):
    async def create(self, data: CardPaymentCreate) -> CardPaymentModel: ...


class IConfirmTransferService(Protocol):
    async def confirm(self, transfer_id: int) -> CardPaymentModel | None: ...


class IReviewPaymentService(Protocol):
    async def review(
        self, id: int, data: CardPaymentReview
    ) -> CardPaymentModel: ...
