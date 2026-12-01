"""Plan Plisio checks, collect provider results and confirm valid invoices."""

from asyncio import gather
from datetime import timedelta
from itertools import batched

from dishka import AsyncContainer
from papilio.infra.db.tools.decorators import transactional
from papilio.infra.scopes import Inject, request_scoped
from papilio.utils.dates import utc_now
from pydantic import SecretStr

from src.apps.finance.crypto.gateways.app.interfaces.configs import (
    IGatewayCredentialService,
)
from src.apps.finance.crypto.gateways.domain.enums.kind import GatewayKind

from ...domain.dtos.confirm import InvoiceConfirmation
from ...domain.dtos.verify import VerifyPolicy, VerifyWork
from ...domain.enums.status import PaymentStatus
from ...domain.models.db import PaymentModel
from ...domain.models.invoice import InvoiceStatusRequest, InvoiceStatusResult
from ...domain.models.verify import VerifyBatch, VerifyItem, VerifyTarget
from ..interfaces.confirm import IConfirmPaymentService
from ..interfaces.plisio import IPlisioClient
from ..interfaces.repositories import IVerifyRepository


class VerifyPipeline:
    def __init__(
        self, container: AsyncContainer, client: IPlisioClient
    ) -> None:
        self.container = container
        self.client = client

    async def plan(self, policy: VerifyPolicy) -> tuple[VerifyWork, ...]:
        """Split at most one bounded selection into worker-sized groups.

        Args:
            policy: Pass limit, maximum groups, and eligible time window.

        Returns:
            Ordered groups carrying only persisted payment identities.
        """
        ids = await self._claim(policy)
        size = (policy.limit + policy.workers - 1) // policy.workers
        return tuple(
            VerifyWork(ids=list(group)) for group in batched(ids, size)
        )

    async def run(self, work: VerifyWork) -> VerifyBatch:
        """Check one group concurrently and commit its matching payments.

        Args:
            work: The selected IDs for one group.

        Returns:
            Provider observations and newly confirmed payment records.
        """
        targets, key = await self._targets(work)
        if key is None:
            outcomes = [InvoiceStatusResult(PaymentStatus.UNKNOWN)] * len(
                targets
            )
        else:
            outcomes = await gather(
                *(
                    self.client.check(
                        InvoiceStatusRequest(
                            target.id,
                            target.gateway_id,
                            target.invoice_ref,
                            key,
                        )
                    )
                    for target in targets
                )
            )
        checked = tuple(
            VerifyItem(target.id, outcome)
            for target, outcome in zip(targets, outcomes, strict=True)
        )
        evidence = tuple(
            item.evidence for item in outcomes if item.evidence is not None
        )
        confirmed = await self._confirm(evidence) if evidence else ()
        return VerifyBatch(checked, confirmed)

    @request_scoped
    @transactional
    async def _claim(
        self, policy: VerifyPolicy, *, repo: IVerifyRepository = Inject()
    ) -> tuple[int, ...]:
        now = utc_now()
        ids = await repo.claim(
            now=now,
            since=now - timedelta(minutes=policy.window_minutes),
            before=now - timedelta(seconds=policy.cooldown_seconds),
            limit=policy.limit,
        )
        return ids

    @request_scoped
    async def _targets(
        self,
        work: VerifyWork,
        *,
        repo: IVerifyRepository = Inject(),
        credentials: IGatewayCredentialService = Inject(),
    ) -> tuple[tuple[VerifyTarget, ...], SecretStr | None]:
        targets = await repo.selected(work.ids)
        # One gateway of each kind owns the selected invoices.
        key = (
            await credentials.api_key(
                targets[0].gateway_id, GatewayKind.PLISIO
            )
            if targets
            else None
        )
        return targets, key

    @request_scoped
    async def _confirm(
        self,
        evidence: tuple[InvoiceConfirmation, ...],
        *,
        confirm: IConfirmPaymentService = Inject(),
    ) -> tuple[PaymentModel, ...]:
        payments = await confirm.confirm_many(evidence)
        return payments
