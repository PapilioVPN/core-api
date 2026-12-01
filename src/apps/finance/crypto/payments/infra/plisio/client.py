"""Create and verify invoices through Plisio."""

from decimal import Decimal
from json import loads
from urllib.parse import quote

from httpx import URL, RequestError, codes
from papilio.infra.http.gateway import BaseGateway
from pydantic import ValidationError

from src.apps.finance.crypto.payments.domain.dtos.confirm import (
    InvoiceConfirmation,
)
from src.apps.finance.crypto.payments.domain.enums.status import PaymentStatus
from src.apps.finance.crypto.payments.domain.models.invoice import (
    InvoiceRequest,
    InvoiceResult,
    InvoiceStatusRequest,
    InvoiceStatusResult,
)

from .results import (
    Invoice,
    InvoiceResponse,
    Operation,
    OperationResponse,
    Operations,
)

_REJECTED = (
    codes.BAD_REQUEST,
    codes.UNAUTHORIZED,
    codes.FORBIDDEN,
    codes.UNPROCESSABLE_ENTITY,
)
_STATUSES = {
    "new": PaymentStatus.PENDING,
    "pending": PaymentStatus.PENDING,
    "pending internal": PaymentStatus.PENDING,
    "expired": PaymentStatus.EXPIRED,
    "cancelled": PaymentStatus.EXPIRED,
}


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

    async def check(
        self, request: InvoiceStatusRequest
    ) -> InvoiceStatusResult:
        """Check the stored invoice and a replacement if the payer switched.

        Args:
            request: Local invoice reference and issuing account credentials.

        Returns:
            Observed status and evidence for the completed invoice.
        """
        params = {"api_key": request.api_key.get_secret_value()}
        ref = quote(request.invoice_ref, safe="")
        operation = await self._operation(
            f"/operations/{ref}", params, OperationResponse[Operation]
        )
        result = InvoiceStatusResult(PaymentStatus.UNKNOWN)
        if (
            operation is not None
            and operation.id == request.invoice_ref
            and operation.type == "invoice"
        ):
            if operation.status == "cancelled duplicate":
                operation = await self._replacement(request, params)
            if operation is not None:
                result = self._status(request, operation)
        return result

    async def _replacement(
        self, request: InvoiceStatusRequest, params: dict[str, str]
    ) -> Operation | None:
        data = await self._operation(
            "/operations",
            params
            | {
                "type": "invoice",
                "status": "completed",
                "search": str(request.payment_id),
            },
            OperationResponse[Operations],
        )
        matches = (
            [
                operation
                for operation in data.operations
                if operation.type == "invoice"
                and operation.status == "completed"
                and operation.parent_id == request.invoice_ref
                and operation.id != request.invoice_ref
                and operation.params is not None
                and str(operation.params.order_number)
                == str(request.payment_id)
            ]
            if data is not None
            else []
        )
        replacement = matches[0] if len(matches) == 1 else None
        return replacement

    async def _operation[T](
        self,
        path: str,
        params: dict[str, str],
        model: type[OperationResponse[T]],
    ) -> T | None:
        data = None
        try:
            response = await self.get(path, params=params)
            if response.is_success:
                payload = loads(response.content, parse_float=Decimal)
                envelope = model.model_validate(payload)
                if envelope.status == "success":
                    data = envelope.data
        except (RequestError, ValueError):
            pass
        return data

    @staticmethod
    def _status(
        request: InvoiceStatusRequest, operation: Operation
    ) -> InvoiceStatusResult:
        status = _STATUSES.get(operation.status, PaymentStatus.UNKNOWN)
        evidence = None
        params = operation.params
        if (
            operation.status == "completed"
            and params is not None
            and params.source_amount is not None
            and params.source_currency is not None
        ):
            status = PaymentStatus.CONFIRMED
            evidence = InvoiceConfirmation(
                request.gateway_id,
                request.invoice_ref,
                operation.id,
                params.source_amount,
                params.source_currency,
            )
        return InvoiceStatusResult(status, evidence)
