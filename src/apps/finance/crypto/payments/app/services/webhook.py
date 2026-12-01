"""Use the addressed provider account to authenticate notifications."""

from src.apps.finance.crypto.gateways.app.interfaces.configs import (
    IGatewayCredentialService,
)
from src.apps.finance.crypto.gateways.domain.enums.kind import GatewayKind

from ...domain.dtos.confirm import InvoiceConfirmation
from ..interfaces.webhook import (
    INowPaymentsWebhookCodec,
    IPlisioWebhookCodec,
)
from ..validators.nowpayments import PaymentValidator


class NowPaymentsWebhookService:
    def __init__(
        self,
        credentials: IGatewayCredentialService,
        codec: INowPaymentsWebhookCodec,
    ) -> None:
        self.credentials = credentials
        self.codec = codec

    async def read(
        self, gateway_id: int, body: bytes, signature: str | None
    ) -> InvoiceConfirmation | None:
        """Verify the bounded notification against the addressed account.

        Args:
            gateway_id: Account identity from the callback path.
            body: Original signed request bytes.
            signature: Signature from the provider header.

        Returns:
            Verified full settlement evidence or None for other updates.

        Raises:
            UnAuthorizedException: Account or signature verification fails.
            ValidationException: A signed notification is malformed.
        """
        secret = await self.credentials.webhook(
            gateway_id, GatewayKind.NOWPAYMENTS
        )
        observation = self.codec.read(gateway_id, body, signature, secret)
        evidence = None
        if observation is not None and PaymentValidator.is_paid(observation):
            evidence = observation.evidence
        return evidence


class PlisioWebhookService:
    def __init__(
        self,
        credentials: IGatewayCredentialService,
        codec: IPlisioWebhookCodec,
    ) -> None:
        self.credentials = credentials
        self.codec = codec

    async def read(
        self, gateway_id: int, body: bytes
    ) -> InvoiceConfirmation | None:
        """Verify the bounded notification against the addressed account.

        Args:
            gateway_id: Account identity from the callback path.
            body: Original signed request bytes.

        Returns:
            Verified settlement evidence or None for a non-final update.

        Raises:
            UnAuthorizedException: Account or signature verification fails.
            ValidationException: A signed notification is malformed.
        """
        key = await self.credentials.api_key(gateway_id, GatewayKind.PLISIO)
        evidence = self.codec.read(gateway_id, body, key)
        return evidence
