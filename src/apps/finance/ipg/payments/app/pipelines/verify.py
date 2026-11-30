"""Check due IPG payments in bounded concurrent batches."""

from asyncio import gather
from itertools import batched

from src.apps.finance.ipg.gateways.domain.enums.kind import GatewayKind
from src.apps.finance.ipg.payments.domain.models.db import PaymentModel
from src.apps.finance.ipg.payments.domain.models.verify import (
    BankConfirmation,
    CheckTarget,
    Verification,
    VerifyBatch,
)

from ....gateways.app.interfaces.configs import IGatewayConfigCodec
from ...domain.dtos.verify import VerifyPolicy, VerifyWork
from ..interfaces.create import IZarinPalClient, IZibalClient
from ..services.reconcile import ReconciliationService


class VerifyPipeline:
    def __init__(
        self,
        reconciliation: ReconciliationService,
        zarinpal: IZarinPalClient,
        zibal: IZibalClient,
        codec: IGatewayConfigCodec,
    ) -> None:
        self.reconciliation = reconciliation
        self.clients = {
            GatewayKind.ZARINPAL: zarinpal,
            GatewayKind.ZIBAL: zibal,
        }
        self.codec = codec

    async def plan(self, policy: VerifyPolicy) -> tuple[VerifyWork, ...]:
        """Reserve one bounded selection and split it into ID-only tasks."""
        ids = await self.reconciliation.claim(policy)
        batches = tuple(
            VerifyWork(ids=list(group))
            for group in batched(ids, policy.parallel)
        )
        return batches

    async def run(self, work: VerifyWork) -> VerifyBatch[PaymentModel]:
        """Obtain one batch of bank observations and complete it as a set."""
        targets = await self.reconciliation.selected(work.ids)
        outcomes = await gather(*(self._verify(target) for target in targets))
        confirmations = tuple(item for item in outcomes if item is not None)
        confirmed = (
            await self.reconciliation.complete(confirmations)
            if confirmations
            else ()
        )
        return VerifyBatch(
            selected=tuple(target.id for target in targets),
            confirmed=confirmed,
        )

    async def check(self, target: CheckTarget) -> PaymentModel | None:
        """Verify outside SQL, then commit the bank reference if present."""
        data = await self._verify(target)
        payment = (
            await self.reconciliation.confirm(data.id, data.code)
            if data is not None
            else None
        )
        return payment

    async def _verify(self, target: CheckTarget) -> BankConfirmation | None:
        merchant = self.codec.open({"merchant_id": target.credential})
        data = None
        if merchant is not None:
            code = await self.clients[target.kind].verify(
                Verification(
                    target.id, target.amount, target.reference, merchant
                ),
            )
            if code and len(code) <= 128:
                data = BankConfirmation(target.id, target.reference, code)
        return data
