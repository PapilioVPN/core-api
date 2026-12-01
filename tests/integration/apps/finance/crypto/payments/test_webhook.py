"""Confirm a signed NOWPayments invoice through its real HTTP entrypoint."""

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
_KIND = GatewayKind.NOWPAYMENTS


@pytest.fixture
async def ipn_secret(
    app: FastAPI, gateway_ids: dict[GatewayKind, int]
) -> AsyncIterator[SecretStr]:
    """Reuse the test account's credentials or create them for this test."""
    container = cast(AsyncContainer, app.state.dishka_container)
    async with container() as scope:
        configs = await scope.get(IConfigService)
        codec = await scope.get(IGatewayConfigCodec)
        current = await configs.find(_KIND)
        created = current is None
        if created:
            settings = GatewayConfig.model_validate(
                {
                    "api_key": "fixture-nowpayments-key",
                    "ipn_secret": "fixture-nowpayments-ipn",
                }
            )
            config = codec.seal(settings)
            assert config is not None
            async with transaction():
                current = await configs.create(
                    ConfigModel(key=_KIND, config=config)
                )
        assert current is not None
        secret = codec.open_webhook(current.config)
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
                            col(CryptoConfigTable.key) == _KIND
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


async def test_confirm_signed_invoice_once(
    app: FastAPI,
    client: AsyncClient,
    gateway_ids: dict[GatewayKind, int],
    ipn_secret: SecretStr,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    container = cast(AsyncContainer, app.state.dishka_container)
    gateway_id = gateway_ids[_KIND]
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
        client, hook, ipn_secret, payload | {"price_amount": "12.34"}
    )
    partial = await post_notice(
        client,
        hook,
        ipn_secret,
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
            await post_notice(client, hook, ipn_secret, payload)

    async with container() as scope:
        payments = await scope.get(IPaymentService)
        stored = await payments.get_by_id(issued.id)
        assert stored.status is PaymentStatus.PENDING
        assert stored.confirmed_at is None

    accepted = await gather(
        post_notice(client, hook, ipn_secret, payload),
        post_notice(client, hook, ipn_secret, payload),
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
        assert [loads(event)["event"] for event in events.scalars()] == [
            {"payment_id": issued.id}
        ]
