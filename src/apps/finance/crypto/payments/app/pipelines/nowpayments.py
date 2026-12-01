"""Issue and verify NOWPayments invoices."""

from dishka import AsyncContainer
from papilio.errors.exceptions import NotFoundException, ValidationException
from papilio.infra.db.tools.decorators import transactional
from papilio.infra.scopes import Inject, request_scoped
from pydantic import SecretStr

from src.apps.finance.crypto.gateways.app.interfaces.configs import (
    IGatewayCredentialService,
)
from src.apps.finance.crypto.gateways.domain.enums.kind import GatewayKind
from src.apps.finance.crypto.payments.app.interfaces.services import (
    IPaymentService,
)
from src.apps.finance.crypto.payments.domain.dtos.confirm import (
    InvoiceConfirmation,
)
from src.apps.finance.crypto.payments.domain.dtos.invoice import (
    InvoiceCreate,
)
from src.apps.finance.crypto.payments.domain.dtos.nowpayments import (
    VerifyPayment,
)
from src.apps.finance.crypto.payments.domain.enums.status import PaymentStatus
from src.apps.finance.crypto.payments.domain.models.db import PaymentModel
from src.apps.finance.crypto.payments.domain.models.invoice import (
    InvoiceRequest,
    InvoiceResult,
)
from src.apps.finance.crypto.payments.domain.models.nowpayments import (
    VerifyResult,
)

from ..interfaces.confirm import IConfirmPaymentService
from ..interfaces.nowpayments import INowPaymentsClient
from ..validators.nowpayments import PaymentValidator


class NowPaymentsInvoicePipeline:
    def __init__(
        self, container: AsyncContainer, client: INowPaymentsClient
    ) -> None:
        self.container = container
        self.client = client

    async def create(self, data: InvoiceCreate) -> PaymentModel:
        """Create a payment and store the result of one NOWPayments request.

        Args:
            data: Selected gateway, rial amount and exact quote terms.

        Returns:
            The stored payment and its invoice outcome.

        Raises:
            NotFoundException: The selected gateway does not exist.
            ValidationException: The provider account cannot issue invoices.
        """
        request = await self._prepare(data)
        invoice = await self.client.create(request)
        payment = await self._record(request.payment_id, invoice)
        return payment

    @request_scoped
    @transactional
    async def _prepare(
        self,
        data: InvoiceCreate,
        *,
        credentials: IGatewayCredentialService = Inject(),
        payments: IPaymentService = Inject(),
    ) -> InvoiceRequest:
        key = await credentials.get(data.gateway_id, GatewayKind.NOWPAYMENTS)
        payment = await payments.create(
            gateway_id=data.gateway_id,
            amount=data.amount,
            quote_amount=data.quote_amount,
            quote_currency=data.quote_currency,
            description=data.description,
        )
        request = InvoiceRequest(
            payment.id,
            payment.quote_amount,
            payment.quote_currency,
            payment.description,
            key,
            str(data.callback_url),
        )
        return request

    @request_scoped
    async def _record(
        self,
        id: int,
        invoice: InvoiceResult,
        *,
        payments: IPaymentService = Inject(),
    ) -> PaymentModel:
        payment = await payments.save_invoice(id, invoice)
        return payment


class NowPaymentsVerifyPipeline:
    def __init__(
        self, container: AsyncContainer, client: INowPaymentsClient
    ) -> None:
        self.container = container
        self.client = client

    async def verify(self, id: int, data: VerifyPayment) -> VerifyResult:
        """Check the provider payment selected by a Finance operator.

        Args:
            id: Internal crypto payment identity.
            data: Validated NOWPayments payment ID from the dashboard.

        Returns:
            The current payment and observed provider status.

        Raises:
            NotFoundException: The internal or provider payment is absent.
            ValidationException: The account or evidence is invalid, or the
                provider status could not be read.
            ConflictException: The payment cannot accept the confirmation.
        """
        payment, key = await self._target(id)
        observation = await self.client.find_status(
            payment.gateway_id, data.payment_id, key
        )
        if observation is None:
            raise NotFoundException(
                message="The NOWPayments payment was not found.",
                message_code="nowpayments_payment_not_found",
                entity="NOWPaymentsPayment",
                identifier="payment_id",
                identifier_value=data.payment_id,
            )
        provider_status = observation.provider_status
        if provider_status is None:
            raise ValidationException(
                message="The NOWPayments status could not be read.",
                message_code="nowpayments_status_unavailable",
                loc=[],
            )
        evidence = PaymentValidator.evidence(
            payment, data.payment_id, observation.evidence
        )
        payment = await self._apply(
            id,
            evidence
            if observation.status is PaymentStatus.CONFIRMED
            else None,
        )
        return VerifyResult(payment, provider_status)

    @request_scoped
    async def _target(
        self,
        id: int,
        *,
        payments: IPaymentService = Inject(),
        credentials: IGatewayCredentialService = Inject(),
    ) -> tuple[PaymentModel, SecretStr]:
        payment = await payments.get_by_id(id)
        PaymentValidator.invoice(payment)
        key = await credentials.api_key(
            payment.gateway_id, GatewayKind.NOWPAYMENTS
        )
        if key is None:
            raise ValidationException(
                message="The payment has no usable NOWPayments configuration.",
                message_code="nowpayments_config_unavailable",
                loc=["id"],
            )
        return payment, key

    @request_scoped
    async def _apply(
        self,
        id: int,
        evidence: InvoiceConfirmation | None,
        *,
        confirm: IConfirmPaymentService = Inject(),
        payments: IPaymentService = Inject(),
    ) -> PaymentModel:
        confirmed = (
            await confirm.confirm(evidence) if evidence is not None else None
        )
        payment = (
            confirmed
            if confirmed is not None
            else await payments.get_by_id(id)
        )
        if evidence is not None:
            PaymentValidator.confirmed(payment, evidence.payment_ref)
        return payment
