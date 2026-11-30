"""Reserve payments and persist bank verification evidence."""

from datetime import timedelta

from dishka import AsyncContainer
from papilio.infra.db.tools.decorators import transactional
from papilio.infra.scopes import Inject, request_scoped
from papilio.utils.dates import utc_now
from papilio_tasks.apps.outbox import OutboxWriter

from src.apps.finance.ipg.gateways.domain.enums.kind import GatewayKind
from src.apps.finance.ipg.payments.app.interfaces.repositories import (
    IVerifyRepository,
)
from src.apps.finance.ipg.payments.domain.models.db import PaymentModel
from src.apps.finance.ipg.payments.domain.models.events import PaymentConfirmed
from src.apps.finance.ipg.payments.domain.models.verify import (
    BankConfirmation,
    CheckTarget,
)

from ...domain.dtos.verify import VerifyPolicy
from ...infra.broker.publishers import payment_confirmed


class ReconciliationService:
    def __init__(self, container: AsyncContainer) -> None:
        self.container = container

    @request_scoped
    @transactional
    async def claim(
        self, policy: VerifyPolicy, *, repo: IVerifyRepository = Inject()
    ) -> tuple[int, ...]:
        """Commit the bounded reservation before SDK requests start."""
        now = utc_now()
        ids = await repo.claim(
            now=now,
            since=now - timedelta(minutes=policy.window_minutes),
            retry_at=now + timedelta(seconds=policy.retry_seconds),
            limit=policy.limit,
        )
        return ids

    @request_scoped
    async def selected(
        self, ids: list[int], *, repo: IVerifyRepository = Inject()
    ) -> tuple[CheckTarget, ...]:
        """Release the read scope before any bank request starts."""
        targets = await repo.selected(ids)
        return targets

    @request_scoped
    @transactional
    async def complete(
        self,
        confirmations: tuple[BankConfirmation, ...],
        *,
        repo: IVerifyRepository = Inject(),
        outbox: OutboxWriter = Inject(),
    ) -> tuple[PaymentModel, ...]:
        """Commit a batch of bank references and their independent events."""
        confirmed = await repo.confirm_many(confirmations, now=utc_now())
        await outbox.append_batch(
            payment_confirmed,
            [PaymentConfirmed(payment_id=item.id) for item in confirmed],
        )
        return confirmed

    @request_scoped
    @transactional
    async def find(
        self,
        kind: GatewayKind,
        reference: str,
        *,
        repo: IVerifyRepository = Inject(),
    ) -> CheckTarget | None:
        """Materialize the stored callback terms before contacting the SDK."""
        target = await repo.find(kind, reference)
        return target

    @request_scoped
    @transactional
    async def confirm(
        self,
        id: int,
        code: str,
        *,
        repo: IVerifyRepository = Inject(),
        outbox: OutboxWriter = Inject(),
    ) -> PaymentModel | None:
        """Commit the bank reference and identity event together."""
        payment = await repo.confirm(id, code=code, now=utc_now())
        if payment is not None:
            await outbox.append(
                payment_confirmed, PaymentConfirmed(payment_id=payment.id)
            )
        return payment
