"""Register an operator's request to check a NOWPayments payment."""

from papilio.infra.db.tools.decorators import transactional
from papilio_tasks.apps.outbox import OutboxWriter

from src.apps.finance.crypto.gateways.app.interfaces.configs import (
    IConfigService,
)
from src.apps.finance.crypto.gateways.app.validators.credentials import (
    CredentialValidator,
)
from src.apps.finance.crypto.gateways.domain.enums.kind import GatewayKind

from ...domain.dtos.nowpayments import VerifyPayment
from ...domain.models.db import PaymentModel
from ...domain.models.events import VerificationRequested
from ...infra.broker.publishers import verification_requested
from ..interfaces.services import IPaymentService
from ..validators.nowpayments import PaymentValidator


class VerificationRequestService:
    def __init__(
        self,
        payments: IPaymentService,
        configs: IConfigService,
        outbox: OutboxWriter,
    ) -> None:
        self.payments = payments
        self.configs = configs
        self.outbox = outbox

    @transactional
    async def request(self, id: int, data: VerifyPayment) -> PaymentModel:
        """Queue a check for an issued NOWPayments invoice.

        Args:
            id: Internal crypto payment identity.
            data: Validated NOWPayments payment ID from the dashboard.

        Returns:
            The stored payment associated with the queued check.

        Raises:
            NotFoundException: The internal payment is absent.
            ConflictException: The payment cannot be checked in its state.
            ValidationException: The NOWPayments configuration is absent.
        """
        payment = await self.payments.get_by_id(id)
        PaymentValidator.invoice(payment)
        config = await self.configs.find_for_gateway(
            payment.gateway_id, GatewayKind.NOWPAYMENTS
        )
        CredentialValidator.config(config)
        await self.outbox.append(
            verification_requested,
            VerificationRequested(
                payment_id=payment.id, provider_payment_id=data.payment_id
            ),
        )
        return payment
