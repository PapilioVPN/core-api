"""Issue hosted invoices and read observed payments from NOWPayments."""

from decimal import Decimal
from json import loads

from httpx import RequestError, codes
from papilio.infra.http.connection import HTTPConnection
from papilio.infra.http.gateway import BaseGateway
from pydantic import SecretStr, ValidationError

from src.apps.finance.crypto.payments.domain.dtos.confirm import (
    InvoiceConfirmation,
)
from src.apps.finance.crypto.payments.domain.enums.status import PaymentStatus
from src.apps.finance.crypto.payments.domain.models.invoice import (
    InvoiceRequest,
    InvoiceResult,
)
from src.apps.finance.crypto.payments.domain.models.nowpayments import (
    StatusResult,
)

from .results import Invoice, PaymentStatusResponse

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

    async def create(self, request: InvoiceRequest) -> InvoiceResult:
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

    async def find_status(
        self, gateway_id: int, reference: str, api_key: SecretStr
    ) -> StatusResult | None:
        """Read the status and original terms of a provider payment.

        Args:
            gateway_id: Issuing account in Core.
            reference: Validated NOWPayments payment ID.
            api_key: Current secret key for the issuing account.

        Returns:
            Observed terms, an unavailable status, or None for a missing ID.
        """
        result = StatusResult()
        try:
            response = await self.get(
                f"/payment/{reference}",
                headers={"x-api-key": api_key.get_secret_value()},
            )
            if response.status_code == codes.NOT_FOUND:
                result = None
            elif response.is_success:
                payload = loads(response.content, parse_float=Decimal)
                observation = PaymentStatusResponse.model_validate(payload)
                evidence = None
                if observation.invoice_id is not None:
                    evidence = InvoiceConfirmation(
                        gateway_id,
                        observation.invoice_id,
                        observation.payment_id,
                        observation.price_amount,
                        observation.price_currency,
                    )
                status = (
                    PaymentStatus.CONFIRMED
                    if observation.payment_status == "finished"
                    else PaymentStatus.PENDING
                )
                result = StatusResult(
                    status, observation.payment_status, evidence
                )
        except (RequestError, ValueError):
            pass
        return result
