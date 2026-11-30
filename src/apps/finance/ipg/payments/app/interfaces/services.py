"""The owning record operations for IPG payments."""

from typing import Protocol

from src.apps.finance.ipg.payments.domain.models.db import PaymentModel
from src.apps.finance.ipg.payments.domain.models.link import ProviderLink


class IPaymentService(Protocol):
    async def create(self, data: PaymentModel) -> PaymentModel: ...

    async def get_by_id(self, id: int) -> PaymentModel: ...

    async def save_link(self, id: int, link: ProviderLink) -> PaymentModel: ...
