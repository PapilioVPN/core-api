"""Create invoices over the NOWPayments hosted invoice API."""

from httpx import RequestError, codes
from papilio.infra.http.connection import HTTPConnection
from papilio.infra.http.gateway import BaseGateway
from pydantic import ValidationError

from src.apps.finance.crypto.payments.domain.enums.status import PaymentStatus
from src.apps.finance.crypto.payments.domain.models.invoice import (
    InvoiceResult,
    NowPaymentsInvoiceRequest,
)

from .results import Invoice

_REJECTED = (
    codes.BAD_REQUEST,
    codes.UNAUTHORIZED,
    codes.FORBIDDEN,
    codes.UNPROCESSABLE_ENTITY,
)


class NowPaymentsClient(BaseGateway):
    __base_url__ = "https://api.nowpayments.io/v1"

    def __init__(self, connection: HTTPConnection) -> None:
        super().__init__(connection)

    async def create(
        self, request: NowPaymentsInvoiceRequest
    ) -> InvoiceResult:
        """Send exact quote terms and classify the observed invoice outcome."""
        result = InvoiceResult(PaymentStatus.UNKNOWN)
        try:
            response = await self.post(
                "/invoice",
                headers={"x-api-key": request.api_key.get_secret_value()},
                json={
                    "price_amount": format(request.quote_amount, "f"),
                    "price_currency": request.quote_currency.lower(),
                    "order_id": str(request.payment_id),
                    "order_description": request.description,
                    "ipn_callback_url": request.callback_url,
                },
            )
            if response.status_code in _REJECTED:
                result = InvoiceResult(PaymentStatus.REJECTED)
            elif response.is_success:
                invoice = Invoice.model_validate_json(response.content)
                result = InvoiceResult(
                    PaymentStatus.PENDING, invoice.id, str(invoice.invoice_url)
                )
        except (RequestError, ValidationError):
            pass
        return result
