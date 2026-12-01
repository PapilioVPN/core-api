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
