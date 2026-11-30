"""Verify a provider redirect using stored evidence."""

from src.apps.finance.ipg.gateways.domain.enums.kind import GatewayKind
from src.apps.finance.ipg.payments.domain.models.db import PaymentModel

from ..pipelines.verify import VerifyPipeline
from ..services.reconcile import ReconciliationService


class CallbackVerificationService:
    def __init__(
        self, reconciliation: ReconciliationService, pipeline: VerifyPipeline
    ) -> None:
        self.reconciliation = reconciliation
        self.pipeline = pipeline

    async def verify(
        self, kind: GatewayKind, reference: str
    ) -> PaymentModel | None:
        """Verify a callback against the stored provider reference.

        Args:
            kind: Provider identified by the callback route.
            reference: Provider token sent with the redirect.

        Returns:
            The confirmed payment if the provider attests settlement.
        """
        target = await self.reconciliation.find(kind, reference)
        payment = None
        if target is not None:
            payment = await self.pipeline.check(target)
        return payment
