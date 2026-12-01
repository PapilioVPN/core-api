"""Issue a NOWPayments invoice for one committed payment."""

from dishka import AsyncContainer
from papilio.infra.db.tools.decorators import transactional
from papilio.infra.scopes import Inject, request_scoped

from src.apps.finance.crypto.gateways.app.interfaces.configs import (
    IGatewayCredentialService,
)
from src.apps.finance.crypto.gateways.domain.enums.kind import GatewayKind
from src.apps.finance.crypto.payments.app.interfaces.services import (
    IPaymentService,
)
from src.apps.finance.crypto.payments.domain.dtos.invoice import (
    NowPaymentsInvoiceCreate,
)
from src.apps.finance.crypto.payments.domain.models.db import PaymentModel
from src.apps.finance.crypto.payments.domain.models.invoice import (
    InvoiceResult,
    NowPaymentsInvoiceRequest,
)

from ..interfaces.nowpayments import INowPaymentsClient


class NowPaymentsInvoicePipeline:
    def __init__(
        self, container: AsyncContainer, client: INowPaymentsClient
    ) -> None:
        self.container = container
        self.client = client

    async def create(self, data: NowPaymentsInvoiceCreate) -> PaymentModel:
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
        data: NowPaymentsInvoiceCreate,
        *,
        credentials: IGatewayCredentialService = Inject(),
        payments: IPaymentService = Inject(),
    ) -> NowPaymentsInvoiceRequest:
        key = await credentials.get(data.gateway_id, GatewayKind.NOWPAYMENTS)
        payment = await payments.create(
            gateway_id=data.gateway_id,
            amount=data.amount,
            quote_amount=data.quote_amount,
            quote_currency=data.quote_currency,
            description=data.description,
        )
        request = NowPaymentsInvoiceRequest(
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
