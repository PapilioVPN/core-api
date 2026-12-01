"""Exercise gateway metadata and protected settings through the panel."""

from decimal import Decimal
from json import loads
from logging import INFO
from typing import cast
from uuid import uuid4

import pytest
from dishka import AsyncContainer
from fastapi import FastAPI
from httpx import AsyncClient, MockTransport, Request, Response
from papilio.errors.exceptions import ConflictException, ValidationException
from papilio.infra.db.uow import PGUnitOfWork
from papilio.infra.http.connection import HTTPConnection
from papilio.infra.redis.client import RedisClient, resolve
from papilio.security.crypto import decrypt
from pydantic import HttpUrl
from sqlalchemy import text

from src.apps.core.access.auth.domain.enums.permissions import AdminPermission
from src.apps.core.access.auth.domain.models.identity import AdminIdentity
from src.apps.core.access.auth.routers.dependencies.identity import (
    current_admin,
)
from src.apps.finance.crypto.payments.app.interfaces.nowpayments import (
    INowPaymentsInvoiceService,
)
from src.apps.finance.crypto.payments.app.interfaces.plisio import (
    IPlisioInvoiceService,
)
from src.apps.finance.crypto.payments.app.interfaces.services import (
    IPaymentService,
)
from src.apps.finance.crypto.payments.domain.dtos.invoice import (
    InvoiceCreate,
)
from src.apps.finance.crypto.payments.domain.enums.status import PaymentStatus
from src.apps.finance.crypto.payments.domain.models.invoice import (
    InvoiceResult,
)
from src.settings.config import CoreSettings

pytestmark = pytest.mark.integration
GATEWAYS = "/admin/crypto/gateways"


async def test_manage_crypto_gateways(
    app: FastAPI,
    client: AsyncClient,
    pg: CoreSettings,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    grants: dict[str, int] = {"finance": AdminPermission.READ}

    async def admin() -> AdminIdentity:
        return AdminIdentity(1, 1, grants, uuid4(), False)

    app.dependency_overrides[current_admin] = admin
    secret = "fixture-crypto-api-key"
    ipn = "fixture-crypto-ipn-secret"
    data = {
        "kind": "nowpayments",
        "title": "Fixture primary %",
        "icon_url": "https://example.invalid/crypto.png",
        "min_amount": 10_000,
        "max_amount": 100_000,
        "config": {
            "api_key": secret,
            "ipn_secret": ipn,
            "unknown_option": "ignored",
        },
    }
    assert (await client.post(GATEWAYS, json=data)).status_code == 403
    grants["finance"] |= AdminPermission.CREATE
    invalid = await client.post(GATEWAYS, json=data | {"kind": "plisio"})
    assert invalid.status_code == 400, invalid.text
    assert secret not in invalid.text and ipn not in invalid.text
    invalid = await client.post(GATEWAYS, json=data | {"max_amount": 9_999})
    assert invalid.status_code == 400, invalid.text
    created = await client.post(GATEWAYS, json=data)
    assert created.status_code == 201, created.text
    assert secret not in created.text and ipn not in created.text
    id = created.json()["data"]["id"]
    assert (await client.post(GATEWAYS, json=data)).status_code == 409

    plisio_created = await client.post(
        GATEWAYS,
        json=data
        | {
            "kind": "plisio",
            "title": "Fixture secondary",
            "is_active": True,
            "config": {"api_key": "plisio-test-key"},
        },
    )
    assert plisio_created.status_code == 201
    plisio_id = plisio_created.json()["data"]["id"]
    page = await client.get(
        GATEWAYS, params={"q": "primary %", "kind": "nowpayments"}
    )
    assert page.status_code == 200, page.text
    assert [row["id"] for row in page.json()["data"]] == [id]
    meta = page.json()["meta"]
    assert meta["pager"]["total_items"] == 1
    facets = {item["key"]: item for item in meta["filters"]}
    assert facets["kind"]["type"] == "checkbox"
    assert facets["kind"]["options"] == [
        {"id": "nowpayments", "label": "NOWPayments", "count": 1},
        {"id": "plisio", "label": "Plisio", "count": 1},
    ]
    expanded = await client.get(
        GATEWAYS, params=[("kind", "nowpayments"), ("kind", "plisio")]
    )
    assert expanded.status_code == 200, expanded.text
    assert expanded.json()["meta"]["pager"]["total_items"] == 2
    assert expanded.json()["meta"]["filters"] == meta["filters"]

    config_path = f"{GATEWAYS}/nowpayments/config"
    config = await client.get(config_path)
    assert config.status_code == 200, config.text
    assert config.json()["data"] == {"key": "nowpayments", "configured": True}
    container = cast(AsyncContainer, app.state.dishka_container)
    redis = await container.get(RedisClient | None)
    key = "finance:crypto:configs:v2:nowpayments"
    if redis is not None:
        raw = await resolve(redis.client.get(key))
        assert raw is not None and secret not in raw and ipn not in raw

    grants["finance"] |= AdminPermission.UPDATE
    path = f"{GATEWAYS}/{id}"
    invalid = await client.patch(path, json={"min_amount": 100_001})
    assert invalid.status_code == 400, invalid.text
    item = await client.get(path)
    assert item.json()["data"]["min_amount"] == 10_000
    updated = await client.patch(
        path, json={"max_amount": None, "is_active": True}
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["data"]["max_amount"] is None

    replacement = {"api_key": "fixture-new-crypto-key", "ipn_secret": ipn}
    rotated = await client.put(f"{path}/config", json=replacement)
    assert rotated.status_code == 200, rotated.text
    assert replacement["api_key"] not in rotated.text
    if redis is not None:
        assert await resolve(redis.client.get(key)) is None

    assert pg.crypto is not None
    async with container() as scope:
        uow = await scope.get(PGUnitOfWork)
        records = await uow.execute(
            text(
                "SELECT config FROM tbl_crypto_configs WHERE gateway_id = :id"
            ),
            {"id": id},
        )
        stored = records.scalar_one()
    assert (
        decrypt(stored["api_key"], pg.crypto.encryption_key)
        == replacement["api_key"]
    )
    assert decrypt(stored["ipn_secret"], pg.crypto.encryption_key) == ipn
    assert "unknown_option" not in stored

    await check_invoices(
        container, monkeypatch, caplog, id, plisio_id, replacement["api_key"]
    )


async def check_invoices(
    container: AsyncContainer,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    nowpayments_id: int,
    plisio_id: int,
    nowpayments_key: str,
) -> None:
    """Issue from both modules and inspect the committed state at dispatch."""
    quote = Decimal("1.234567890123456789")
    nowpayments = await container.get(INowPaymentsInvoiceService)
    plisio = await container.get(IPlisioInvoiceService)
    connection = await container.get(HTTPConnection)
    calls = []

    async def respond(request: Request) -> Response:
        calls.append(request.url.host)
        if request.url.host == "api.nowpayments.io":
            assert request.headers["x-api-key"] == nowpayments_key
            body = loads(request.content)
            assert body["ipn_callback_url"] == str(callback_url)
            id = int(body["order_id"])
        else:
            assert request.url.params["api_key"] == "plisio-test-key"
            assert (
                request.url.params["callback_url"] == f"{plisio_url}?json=true"
            )
            id = int(request.url.params["order_number"])

        async with container() as scope:
            payments = await scope.get(IPaymentService)
            record = await payments.get_by_id(id)
        assert record.status is PaymentStatus.ISSUING
        assert record.quote_amount == quote

        if request.url.host == "api.nowpayments.io":
            response = Response(
                201,
                json={
                    "id": f"now-{id}",
                    "invoice_url": "https://example.invalid/now",
                },
            )
        elif len(calls) == 2:
            response = Response(
                200,
                json={
                    "status": "success",
                    "data": {
                        "txn_id": f"plisio-{id}",
                        "invoice_url": "https://example.invalid/plisio",
                    },
                },
            )
        else:
            response = Response(503)
        return response

    callback_url = HttpUrl(
        f"https://example.invalid/hooks/crypto/nowpayments/{nowpayments_id}"
    )
    terms = InvoiceCreate(
        nowpayments_id, 10_000, quote, "USD", "Invoice test", callback_url
    )
    plisio_url = HttpUrl(
        f"https://example.invalid/hooks/crypto/plisio/{plisio_id}"
    )
    plisio_terms = InvoiceCreate(
        plisio_id, 10_000, quote, "USD", "Invoice test", plisio_url
    )
    async with AsyncClient(transport=MockTransport(respond)) as http:
        with (
            monkeypatch.context() as patch,
            caplog.at_level(INFO, logger="httpx"),
        ):
            patch.setattr(connection, "client", http)
            with pytest.raises(ValidationException):
                await nowpayments.create(plisio_terms)
            assert calls == []

            first = await nowpayments.create(terms)
            second = await plisio.create(plisio_terms)
            uncertain = await plisio.create(plisio_terms)

    assert (first.status, first.invoice_ref, first.pay_url) == (
        PaymentStatus.PENDING,
        f"now-{first.id}",
        "https://example.invalid/now",
    )
    assert (second.status, second.invoice_ref, second.pay_url) == (
        PaymentStatus.PENDING,
        f"plisio-{second.id}",
        "https://example.invalid/plisio",
    )
    assert first.payment_ref is None and second.payment_ref is None
    assert (uncertain.status, uncertain.invoice_ref, uncertain.pay_url) == (
        PaymentStatus.UNKNOWN,
        None,
        None,
    )
    assert calls == ["api.nowpayments.io", "api.plisio.net", "api.plisio.net"]
    assert "api.nowpayments.io/v1/invoice" in caplog.text
    assert "plisio-test-key" not in caplog.text

    async with container() as scope:
        payments = await scope.get(IPaymentService)
        saved = await payments.get_by_id(second.id)
        assert saved.invoice_ref == second.invoice_ref
        assert (
            await payments.get_by_id(uncertain.id)
        ).status is PaymentStatus.UNKNOWN
        with pytest.raises(ConflictException):
            await payments.save_invoice(
                second.id, InvoiceResult(PaymentStatus.REJECTED)
            )
