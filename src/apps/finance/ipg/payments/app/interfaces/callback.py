"""Verification requested by a provider redirect."""

from typing import Protocol

from src.apps.finance.ipg.gateways.domain.enums.kind import GatewayKind
from src.apps.finance.ipg.payments.domain.models.db import PaymentModel


class ICallbackVerificationService(Protocol):
    async def verify(
        self, kind: GatewayKind, reference: str
    ) -> PaymentModel | None: ...
