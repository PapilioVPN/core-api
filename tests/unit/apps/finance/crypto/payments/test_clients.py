"""Check the provider wire formats and classified invoice outcomes."""

from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from dataclasses import replace
from decimal import Decimal
from json import loads

import pytest
from httpx import AsyncClient, MockTransport, ReadTimeout, Request, Response
from papilio.infra.http.connection import HTTPConnection
from pydantic import SecretStr

from src.apps.finance.crypto.payments.domain.enums.status import PaymentStatus
from src.apps.finance.crypto.payments.domain.models.invoice import (
    InvoiceRequest,
    InvoiceStatusRequest,
)
from src.apps.finance.crypto.payments.infra.nowpayments.client import (
    NowPaymentsClient,
)
from src.apps.finance.crypto.payments.infra.plisio.client import PlisioClient

pytestmark = pytest.mark.unit


@pytest.fixture
def invoice() -> InvoiceRequest:
    return InvoiceRequest(
        71,
        Decimal("1.234567890123456789"),
        "USD",
        "Example",
        SecretStr("key"),
        "https://example.invalid/hooks/crypto/nowpayments/12",
    )


@asynccontextmanager
async def connection(
    handler: Callable[[Request], Response],
) -> AsyncIterator[HTTPConnection]:
    client = HTTPConnection(
        max_connections=1,
        max_keepalive_connections=0,
        keepalive_expiry=0,
        timeout=1,
        connect_timeout=1,
    )
    await client.close()
    async with AsyncClient(transport=MockTransport(handler)) as pool:
        client.client = pool
        yield client


async def test_nowpayments_sends_exact_quote(
    invoice: InvoiceRequest,
) -> None:
    def respond(request: Request) -> Response:
        assert request.method == "POST"
        assert request.url.path == "/v1/invoice"
        assert request.headers["x-api-key"] == "key"
        assert loads(request.content) == {
            "price_amount": "1.234567890123456789",
            "price_currency": "usd",
            "order_id": "71",
            "order_description": "Example",
            "ipn_callback_url": "https://example.invalid/hooks/crypto/nowpayments/12",
        }
        return Response(
            201,
            json={"id": 123, "invoice_url": "https://pay.example/123"},
        )

    async with connection(respond) as http:
        result = await NowPaymentsClient(http).create(invoice)
    assert result.status is PaymentStatus.PENDING
    assert (result.invoice_ref, result.url) == (
        "123",
        "https://pay.example/123",
    )


async def test_plisio_sends_exact_quote(
    invoice: InvoiceRequest,
) -> None:
    invoice = replace(
        invoice,
        callback_url="https://example.invalid/hooks/crypto/plisio/12?mode=test&json=false",
    )

    def respond(request: Request) -> Response:
        assert request.method == "GET"
        assert request.url.path == "/api/v1/invoices/new"
        assert dict(request.url.params) == {
            "source_amount": "1.234567890123456789",
            "source_currency": "USD",
            "order_number": "71",
            "order_name": "Example",
            "callback_url": (
                "https://example.invalid/hooks/crypto/plisio/12?mode=test&json=true"
            ),
            "api_key": "key",
        }
        return Response(
            200,
            json={
                "status": "success",
                "data": {
                    "txn_id": "fixture",
                    "invoice_url": "https://pay.example/fixture",
                },
            },
        )

    async with connection(respond) as http:
        result = await PlisioClient(http).create(invoice)
    assert result.status is PaymentStatus.PENDING
    assert (result.invoice_ref, result.url) == (
        "fixture",
        "https://pay.example/fixture",
    )


@pytest.mark.parametrize(
    ("code", "status", "params", "expected"),
    [
        (200, "completed", True, PaymentStatus.CONFIRMED),
        (200, "completed", False, PaymentStatus.UNKNOWN),
        (200, "pending", False, PaymentStatus.PENDING),
        (429, "completed", True, PaymentStatus.UNKNOWN),
    ],
)
async def test_plisio_checks_exact_invoice(
    code: int, status: str, params: bool, expected: PaymentStatus
) -> None:
    def respond(request: Request) -> Response:
        assert request.method == "GET"
        assert request.url.path == "/api/v1/operations/fixture"
        assert request.url.params["api_key"] == "key"
        row = {"id": "fixture", "type": "invoice", "status": status}
        data: dict[str, object] = dict(row)
        if params:
            data["params"] = {
                "source_amount": "1.234567890123456789",
                "source_currency": "USD",
            }
        return Response(code, json={"status": "success", "data": data})

    async with connection(respond) as http:
        result = await PlisioClient(http).check(
            InvoiceStatusRequest(71, 12, "fixture", SecretStr("key"))
        )
    assert result.status is expected
    if expected is PaymentStatus.CONFIRMED:
        assert result.evidence is not None
        assert result.evidence.gateway_id == 12
        assert result.evidence.invoice_ref == "fixture"
        assert result.evidence.payment_ref == "fixture"
        assert result.evidence.quote_amount == Decimal("1.234567890123456789")
        assert result.evidence.quote_currency == "USD"
    else:
        assert result.evidence is None


async def test_plisio_checks_only_related_replacement() -> None:
    def respond(request: Request) -> Response:
        if request.url.path == "/api/v1/operations/fixture":
            data = {
                "id": "fixture",
                "type": "invoice",
                "status": "cancelled duplicate",
            }
        else:
            assert request.url.path == "/api/v1/operations"
            assert request.url.params["search"] == "71"
            assert request.url.params["status"] == "completed"
            child = {
                "id": "child",
                "parent_id": "fixture",
                "type": "invoice",
                "status": "completed",
                "params": {
                    "order_number": "71",
                    "source_amount": "2",
                    "source_currency": "usd",
                },
            }
            data = {
                "operations": [
                    {**child, "id": "unrelated", "parent_id": "other"},
                    child,
                ]
            }
        return Response(200, json={"status": "success", "data": data})

    async with connection(respond) as http:
        result = await PlisioClient(http).check(
            InvoiceStatusRequest(71, 12, "fixture", SecretStr("key"))
        )
    assert result.evidence is not None
    assert result.evidence.invoice_ref == "fixture"
    assert result.evidence.payment_ref == "child"


@pytest.mark.parametrize(
    ("status_code", "payload", "status"),
    [
        (400, {}, PaymentStatus.REJECTED),
        (429, {}, PaymentStatus.UNKNOWN),
        (503, {}, PaymentStatus.UNKNOWN),
        (200, {"id": 123}, PaymentStatus.UNKNOWN),
        (
            200,
            {"id": 123, "invoice_url": "javascript:alert(1)"},
            PaymentStatus.UNKNOWN,
        ),
    ],
)
async def test_nowpayments_classifies_failure(
    invoice: InvoiceRequest,
    status_code: int,
    payload: dict[str, int | str],
    status: PaymentStatus,
) -> None:
    async with connection(
        lambda _: Response(status_code, json=payload)
    ) as http:
        result = await NowPaymentsClient(http).create(invoice)
    assert result.status is status
    assert (result.invoice_ref, result.url) == (None, None)


async def test_plisio_distinguishes_rejection_from_timeout(
    invoice: InvoiceRequest,
) -> None:
    def timeout(request: Request) -> Response:
        raise ReadTimeout("Fixture timeout", request=request)

    async with (
        connection(
            lambda _: Response(200, json={"status": "error"})
        ) as rejected,
        connection(timeout) as timed_out,
    ):
        failure = await PlisioClient(rejected).create(invoice)
        unknown = await PlisioClient(timed_out).create(invoice)
    assert failure.status is PaymentStatus.REJECTED
    assert unknown.status is PaymentStatus.UNKNOWN
