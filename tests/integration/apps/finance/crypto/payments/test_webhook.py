"""Confirm signed invoices through the actual provider callback routes."""

from asyncio import gather
from collections.abc import AsyncIterator
from decimal import Decimal
from hmac import digest
from json import dumps, loads
from typing import cast
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from dishka import AsyncContainer
from fastapi import FastAPI
from httpx import AsyncClient, Response
from papilio.infra.db.transaction import transaction
from papilio.infra.db.uow import PGUnitOfWork
from papilio_tasks.apps.outbox import OutboxWriter
from pydantic import SecretStr
from sqlalchemy import delete, select
from sqlmodel import col

from src.apps.finance.crypto.gateways.app.interfaces.configs import (
    IConfigService,
    IGatewayConfigCodec,
)
from src.apps.finance.crypto.gateways.domain.dtos.crud import GatewayConfig
from src.apps.finance.crypto.gateways.domain.enums.kind import GatewayKind
from src.apps.finance.crypto.gateways.domain.models.db import ConfigModel
from src.apps.finance.crypto.gateways.infra.pg.tables import CryptoConfigTable
from src.apps.finance.crypto.payments.app.interfaces.services import (
    IPaymentService,
)
from src.apps.finance.crypto.payments.domain.enums.status import PaymentStatus
from src.apps.finance.crypto.payments.domain.models.invoice import (
    InvoiceResult,
)
from src.apps.finance.crypto.payments.infra.broker.config import BrokerConfig
from src.bootstrap.outbox import pending

pytestmark = pytest.mark.integration


@pytest.fixture
async def webhook_key(
    app: FastAPI, gateway_ids: dict[GatewayKind, int], kind: GatewayKind
) -> AsyncIterator[SecretStr]:
    """Reuse the test account's credentials or create them for this test."""
    container = cast(AsyncContainer, app.state.dishka_container)
    gateway_id = gateway_ids[kind]
    async with container() as scope:
        configs = await scope.get(IConfigService)
        codec = await scope.get(IGatewayConfigCodec)
        current = await configs.find(gateway_id)
        created = current is None
        if created:
            data = {"api_key": "fixture-provider-api-key"}
            if kind is GatewayKind.NOWPAYMENTS:
                data["ipn_secret"] = "fixture-nowpayments-ipn"
            settings = GatewayConfig.model_validate(data)
            config = codec.seal(settings)
            assert config is not None
            async with transaction():
                current = await configs.create(
                    ConfigModel(gateway_id=gateway_id, config=config)
                )
        assert current is not None
        secret = (
            codec.open_webhook(current.config)
            if kind is GatewayKind.NOWPAYMENTS
            else codec.open(current.config)
        )
        assert secret is not None
    try:
        yield secret
    finally:
        if created:
            async with container() as scope:
                uow = await scope.get(PGUnitOfWork)
                async with transaction():
                    await uow.execute(
                        delete(CryptoConfigTable).where(
                            col(CryptoConfigTable.gateway_id) == gateway_id
                        )
                    )


async def post_notice(
    client: AsyncClient, path: str, secret: SecretStr, data: dict[str, str]
) -> Response:
    normalized = dumps(data, separators=(",", ":"), sort_keys=True).encode()
    signature = digest(
        secret.get_secret_value().encode(), normalized, "sha512"
    ).hex()
    result = await client.post(
        path, json=data, headers={"x-nowpayments-sig": signature}
    )
    return result


@pytest.mark.parametrize("kind", [GatewayKind.NOWPAYMENTS])
async def test_confirm_signed_invoice_once(
    app: FastAPI,
    client: AsyncClient,
    gateway_ids: dict[GatewayKind, int],
    webhook_key: SecretStr,
    kind: GatewayKind,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    container = cast(AsyncContainer, app.state.dishka_container)
    gateway_id = gateway_ids[kind]
    hook = f"/hooks/crypto/nowpayments/{gateway_id}"
    quote = Decimal("12.34567890123456789")
    invoice_ref = uuid4().hex
    async with container() as scope:
        payments = await scope.get(IPaymentService)
        payment = await payments.create(
            gateway_id=gateway_id,
            amount=1_000_000,
            quote_amount=quote,
            quote_currency="USD",
            description="Issued invoice",
        )
        issued = await payments.save_invoice(
            payment.id,
            InvoiceResult(
                PaymentStatus.PENDING,
                invoice_ref,
                "https://example.invalid/invoice",
            ),
        )
    payload = {
        "invoice_id": invoice_ref,
        "payment_id": "456",
        "payment_status": "finished",
        "price_amount": str(quote),
        "price_currency": "usd",
    }

    assert (
        await client.post(
            hook, json=payload, headers={"x-nowpayments-sig": "bad"}
        )
    ).status_code == 401
    assert (await client.post(hook, content=b"x" * 16_385)).status_code == 413

    mismatch = await post_notice(
        client, hook, webhook_key, payload | {"price_amount": "12.34"}
    )
    partial = await post_notice(
        client,
        hook,
        webhook_key,
        payload | {"payment_status": "partially_paid"},
    )
    assert mismatch.status_code == partial.status_code == 200

    with monkeypatch.context() as patch:
        patch.setattr(
            OutboxWriter,
            "append",
            AsyncMock(side_effect=RuntimeError("fixture outbox failure")),
        )
        with pytest.raises(RuntimeError, match="fixture outbox failure"):
            await post_notice(client, hook, webhook_key, payload)

    async with container() as scope:
        payments = await scope.get(IPaymentService)
        stored = await payments.get_by_id(issued.id)
        assert stored.status is PaymentStatus.PENDING
        assert stored.confirmed_at is None

    accepted = await gather(
        post_notice(client, hook, webhook_key, payload),
        post_notice(client, hook, webhook_key, payload),
    )
    assert [response.status_code for response in accepted] == [200, 200]

    async with container() as scope:
        payments = await scope.get(IPaymentService)
        stored = await payments.get_by_id(issued.id)
        assert stored.status is PaymentStatus.CONFIRMED
        assert stored.payment_ref == "456"
        assert stored.confirmed_at is not None
        assert (stored.amount, stored.quote_amount) == (1_000_000, quote)
        uow = await scope.get(PGUnitOfWork)
        events = await uow.execute(
            select(pending.c.payload).where(
                pending.c.queue == BrokerConfig.confirmed
            )
        )
        payloads = [loads(event)["event"] for event in events.scalars()]
        assert payloads.count({"payment_id": issued.id}) == 1


def plisio_notice(payload: dict[str, str], key: SecretStr) -> dict[str, str]:
    signed = dumps(payload, separators=(",", ":"), ensure_ascii=False).encode()
    signature = digest(key.get_secret_value().encode(), signed, "sha1").hex()
    return {**payload, "verify_hash": signature}


@pytest.mark.parametrize("kind", [GatewayKind.PLISIO])
@pytest.mark.parametrize("switched", [False, True])
async def test_confirm_plisio_invoice(
    app: FastAPI,
    client: AsyncClient,
    gateway_ids: dict[GatewayKind, int],
    webhook_key: SecretStr,
    kind: GatewayKind,
    switched: bool,
) -> None:
    container = cast(AsyncContainer, app.state.dishka_container)
    gateway_id = gateway_ids[kind]
    hook = f"/hooks/crypto/plisio/{gateway_id}"
    invoice_ref = uuid4().hex
    payment_ref = uuid4().hex if switched else invoice_ref
    quote = Decimal("12.34567890123456789")

    async with container() as scope:
        payments = await scope.get(IPaymentService)
        payment = await payments.create(
            gateway_id=gateway_id,
            amount=1_000_000,
            quote_amount=quote,
            quote_currency="USD",
            description="Issued invoice",
        )
        issued = await payments.save_invoice(
            payment.id,
            InvoiceResult(
                PaymentStatus.PENDING,
                invoice_ref,
                "https://example.invalid/invoice",
            ),
        )

    payload = {
        "txn_id": payment_ref,
        "ipn_type": "invoice",
        "status": "completed",
        "source_amount": str(quote),
        "source_currency": "USD",
    }
    if switched:
        payload["switch_id"] = invoice_ref

    signed = plisio_notice(payload, webhook_key)
    denied = await client.post(hook, json={**signed, "verify_hash": "bad"})
    assert denied.status_code == 401, denied.text

    mismatch = plisio_notice(
        {**payload, "source_currency": "EUR"}, webhook_key
    )
    duplicate = plisio_notice(
        {**payload, "status": "cancelled duplicate"}, webhook_key
    )
    assert (await client.post(hook, json=mismatch)).status_code == 200
    assert (await client.post(hook, json=duplicate)).status_code == 200
    async with container() as scope:
        payments = await scope.get(IPaymentService)
        waiting = await payments.get_by_id(issued.id)
        assert waiting.status is PaymentStatus.PENDING

    accepted = await gather(
        client.post(hook, json=signed),
        client.post(hook, json=signed),
    )
    assert [response.status_code for response in accepted] == [200, 200]

    async with container() as scope:
        payments = await scope.get(IPaymentService)
        stored = await payments.get_by_id(issued.id)
        assert stored.status is PaymentStatus.CONFIRMED
        assert stored.invoice_ref == invoice_ref
        assert stored.payment_ref == payment_ref
        assert stored.confirmed_at is not None
        uow = await scope.get(PGUnitOfWork)
        events = await uow.execute(
            select(pending.c.payload).where(
                pending.c.queue == BrokerConfig.confirmed
            )
        )
        payloads = [loads(event)["event"] for event in events.scalars()]
        assert payloads.count({"payment_id": issued.id}) == 1
