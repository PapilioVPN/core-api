"""Issue and verify NOWPayments invoices."""

from dishka import AsyncContainer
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
from src.apps.finance.crypto.payments.domain.enums.status import PaymentStatus
from src.apps.finance.crypto.payments.domain.enums.verification import (
    VerifyStatus,
)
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

    async def verify(self, id: int, reference: str) -> VerifyResult:
        """Reconcile a queued NOWPayments check with its stored invoice.

        Args:
            id: Internal crypto payment identity.
            reference: Validated NOWPayments payment ID.

        Returns:
            The stored payment and the outcome of the check.

        Raises:
            NotFoundException: The internal payment is absent.
        """
        payment, key = await self._target(id)
        result = VerifyResult(payment, VerifyStatus.INELIGIBLE)
        if payment.status is PaymentStatus.CONFIRMED:
            status = self._confirmation_status(payment, reference)
            result = VerifyResult(payment, status)
        elif key is not None:
            observation = await self.client.find_status(
                payment.gateway_id, reference, key
            )
            check = PaymentValidator.check(payment, reference, observation)
            status = check.status
            if check.confirmation is not None:
                payment = await self._confirm(id, check.confirmation)
                status = self._confirmation_status(payment, reference)
            result = VerifyResult(payment, status, check.provider_status)
        elif (
            payment.status is PaymentStatus.PENDING
            and payment.invoice_ref is not None
        ):
            result = VerifyResult(payment, VerifyStatus.UNAVAILABLE)
        return result

    @request_scoped
    async def _target(
        self,
        id: int,
        *,
        payments: IPaymentService = Inject(),
        credentials: IGatewayCredentialService = Inject(),
    ) -> tuple[PaymentModel, SecretStr | None]:
        payment = await payments.get_by_id(id)
        key = None
        if (
            payment.status is PaymentStatus.PENDING
            and payment.invoice_ref is not None
        ):
            key = await credentials.api_key(
                payment.gateway_id, GatewayKind.NOWPAYMENTS
            )
        return payment, key

    @request_scoped
    async def _confirm(
        self,
        id: int,
        evidence: InvoiceConfirmation,
        *,
        confirm: IConfirmPaymentService = Inject(),
        payments: IPaymentService = Inject(),
    ) -> PaymentModel:
        confirmed = await confirm.confirm(evidence)
        payment = (
            confirmed
            if confirmed is not None
            else await payments.get_by_id(id)
        )
        return payment

    @staticmethod
    def _confirmation_status(
        payment: PaymentModel, reference: str
    ) -> VerifyStatus:
        status = VerifyStatus.INELIGIBLE
        if payment.status is PaymentStatus.CONFIRMED:
            status = (
                VerifyStatus.CONFIRMED
                if payment.payment_ref == reference
                else VerifyStatus.MISMATCH
            )
        return status
