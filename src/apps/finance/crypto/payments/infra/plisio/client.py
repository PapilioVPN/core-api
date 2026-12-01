"""Create invoices over the Plisio hosted invoice API."""

from httpx import URL, RequestError, codes
from papilio.infra.http.gateway import BaseGateway
from pydantic import ValidationError

from src.apps.finance.crypto.payments.domain.enums.status import PaymentStatus
from src.apps.finance.crypto.payments.domain.models.invoice import (
    InvoiceRequest,
    InvoiceResult,
)

from .results import Invoice, InvoiceResponse

_REJECTED = (
    codes.BAD_REQUEST,
    codes.UNAUTHORIZED,
    codes.FORBIDDEN,
    codes.UNPROCESSABLE_ENTITY,
)


class PlisioClient(BaseGateway):
    __base_url__ = "https://api.plisio.net/api/v1"

    async def create(self, request: InvoiceRequest) -> InvoiceResult:
        """Send exact quote terms and classify the observed invoice outcome."""
        callback = URL(request.callback_url).copy_set_param("json", "true")
        result = InvoiceResult(PaymentStatus.UNKNOWN)
        try:
            response = await self.get(
                "/invoices/new",
                params={
                    "source_amount": format(request.quote_amount, "f"),
                    "source_currency": request.quote_currency.upper(),
                    "order_number": str(request.payment_id),
                    "order_name": request.description,
                    "callback_url": str(callback),
                    "api_key": request.api_key.get_secret_value(),
                },
            )
            if response.status_code in _REJECTED:
                result = InvoiceResult(PaymentStatus.REJECTED)
            elif response.is_success:
                envelope = InvoiceResponse.model_validate_json(
                    response.content
                )
                if envelope.status == "success":
                    invoice = Invoice.model_validate(envelope.data)
                    result = InvoiceResult(
                        PaymentStatus.PENDING,
                        invoice.txn_id,
                        str(invoice.invoice_url),
                    )
                elif envelope.status == "error":
                    result = InvoiceResult(PaymentStatus.REJECTED)
        except (RequestError, ValidationError):
            pass
        return result
