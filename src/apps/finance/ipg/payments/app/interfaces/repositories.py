"""PostgreSQL contracts consumed by the application services."""

from datetime import datetime
from typing import Protocol

from src.apps.finance.ipg.gateways.domain.enums.kind import GatewayKind
from src.apps.finance.ipg.payments.domain.models.db import PaymentModel
from src.apps.finance.ipg.payments.domain.models.link import ProviderLink
from src.apps.finance.ipg.payments.domain.models.verify import (
    BankConfirmation,
    CheckTarget,
)


class IPaymentRepository(Protocol):
    async def create(self, data: PaymentModel) -> PaymentModel: ...

    async def get_by_id(self, id: int) -> PaymentModel | None: ...

    async def save_link(
        self, id: int, link: ProviderLink, *, check_at: datetime | None
    ) -> PaymentModel | None: ...


class IVerifyRepository(Protocol):
    async def claim(
        self, *, now: datetime, since: datetime, retry_at: datetime, limit: int
    ) -> tuple[int, ...]: ...

    async def confirm(
        self, id: int, *, code: str, now: datetime
    ) -> PaymentModel | None: ...

    async def confirm_many(
        self, confirmations: tuple[BankConfirmation, ...], *, now: datetime
    ) -> tuple[PaymentModel, ...]: ...

    async def find(
        self, kind: GatewayKind, reference: str
    ) -> CheckTarget | None: ...

    async def selected(self, ids: list[int]) -> tuple[CheckTarget, ...]: ...
