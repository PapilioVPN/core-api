"""Reconcile a hosted NOWPayments payment through Finance."""

from asyncio import Event, create_subprocess_exec, sleep, timeout, wait_for
from contextlib import AsyncExitStack
from decimal import Decimal
from hmac import digest
from json import loads
from os import environ
from pathlib import Path
from sys import executable
from typing import cast
from uuid import uuid4

import orjson
import pytest
import yaml
from dishka import AsyncContainer
from fastapi import FastAPI
from httpx import AsyncClient, Response
from nats import connect
from nats.errors import TimeoutError as NatsTimeout
from papilio.infra.db.uow import PGUnitOfWork, UnitOfWork
from pydantic import SecretStr
from sqlalchemy import select

from src.apps.core.access.auth.domain.enums.permissions import AdminPermission
from src.apps.core.access.auth.domain.models.identity import AdminIdentity
from src.apps.core.access.auth.routers.dependencies.identity import (
    current_admin,
)
from src.apps.finance.crypto.gateways.app.interfaces.configs import (
    IConfigService,
    IGatewayConfigCodec,
)
from src.apps.finance.crypto.gateways.domain.enums.kind import GatewayKind
from src.apps.finance.crypto.payments.app.interfaces.nowpayments import (
    INowPaymentsVerifyService,
)
from src.apps.finance.crypto.payments.app.interfaces.services import (
    IPaymentService,
)
from src.apps.finance.crypto.payments.domain.enums.status import PaymentStatus
from src.apps.finance.crypto.payments.domain.enums.verification import (
    VerifyStatus,
)
from src.apps.finance.crypto.payments.domain.models.db import PaymentModel
from src.apps.finance.crypto.payments.domain.models.invoice import (
    InvoiceResult,
)
from src.apps.finance.crypto.payments.infra.broker.config import BrokerConfig
from src.apps.finance.crypto.payments.infra.nowpayments.client import (
    NowPaymentsClient,
)
from src.bootstrap.events import create_events
from src.bootstrap.outbox import pending
from src.settings.config import CoreSettings, NatsConfig

pytestmark = pytest.mark.integration


@pytest.fixture
async def issued(
    app: FastAPI, gateway_ids: dict[GatewayKind, int], kind: GatewayKind
) -> PaymentModel:
    container = cast(AsyncContainer, app.state.dishka_container)
    async with container() as scope:
        payments = await scope.get(IPaymentService)
        payment = await payments.create(
            gateway_id=gateway_ids[kind],
            amount=1_000_000,
            quote_amount=Decimal("12.34567890123456789"),
            quote_currency="USD",
            description="Verify issued invoice",
        )
        result = await payments.save_invoice(
            payment.id,
            InvoiceResult(
                PaymentStatus.PENDING,
                uuid4().hex,
                "https://example.invalid/invoice",
            ),
        )
    return result


@pytest.mark.parametrize("kind", [GatewayKind.NOWPAYMENTS])
@pytest.mark.parametrize("callback_wins", [False, True])
async def test_verify_nowpayments(
    app: FastAPI,
    client: AsyncClient,
    issued: PaymentModel,
    webhook_key: SecretStr,
    monkeypatch: pytest.MonkeyPatch,
    callback_wins: bool,
    pg: CoreSettings,
    tmp_path: Path,
) -> None:
    url = environ.get("PAPILIOVPN_TEST_NATS_URL")
    if not url:
        pytest.skip("Set PAPILIOVPN_TEST_NATS_URL to an isolated JetStream")
    pg.nats = NatsConfig(servers=[url])
    config_file = tmp_path / "relay.yml"
    config_file.write_text(yaml.safe_dump(pg.model_dump(mode="json")))
    grants: dict[str, int] = {
        "finance": AdminPermission.READ | AdminPermission.CREATE
    }

    async def admin() -> AdminIdentity:
        return AdminIdentity(1, 1, grants, uuid4(), False)

    app.dependency_overrides[current_admin] = admin
    gateway_id = issued.gateway_id
    container = cast(AsyncContainer, app.state.dishka_container)
    ref = "5745459419"
    async with container() as scope:
        configs = await scope.get(IConfigService)
        codec = await scope.get(IGatewayConfigCodec)
        config = await configs.find(gateway_id)
        assert config is not None
        api_key = codec.open(config.config)
        assert api_key is not None

    detail = f"/admin/crypto/payments/{issued.id}"
    path = f"{detail}/verify"
    data = {"payment_id": ref}
    assert (await client.post(path, json=data)).status_code == 403
    grants["finance"] = AdminPermission.UPDATE
    assert (await client.get(detail)).status_code == 403
    grants["finance"] |= AdminPermission.READ
    invalid = await client.post(path, json={"payment_id": "../example"})
    assert invalid.status_code == 422

    notice = {
        "payment_id": ref,
        "invoice_id": issued.invoice_ref,
        "payment_status": "finished",
        "price_amount": str(issued.quote_amount),
        "price_currency": "usd",
        "pay_amount": "0.01234567890123456789",
        "actually_paid": "0.01234567890123456789",
    }
    started, release = Event(), Event()

    async def get(
        self: NowPaymentsClient, path: str, *, headers: dict[str, str]
    ) -> Response:
        assert UnitOfWork.current() is None
        assert path == f"/payment/{ref}"
        assert headers == {"x-api-key": api_key.get_secret_value()}
        started.set()
        if callback_wins:
            await release.wait()
        return Response(200, json=notice)

    monkeypatch.setattr(NowPaymentsClient, "get", get)
    accepted = await client.post(path, json=data)
    assert accepted.status_code == 202, accepted.text
    assert accepted.json()["data"] == {"payment_id": issued.id}
    assert not started.is_set()
    prior = await client.get(detail)
    assert prior.status_code == 200
    assert prior.json()["data"]["status"] == "pending"

    event = {"payment_id": issued.id, "provider_payment_id": ref}
    async with container() as scope:
        uow = await scope.get(PGUnitOfWork)
        rows = await uow.execute(
            select(pending.c.payload).where(
                pending.c.queue == BrokerConfig.verification_requested
            )
        )
        assert [loads(row)["event"] for row in rows.scalars()] == [event]

    worker = create_events(pg)
    async with AsyncExitStack() as stack:
        stack.push_async_callback(worker.stop)
        await worker.start()
        connection = await connect(url)
        stack.push_async_callback(connection.close)
        jetstream = connection.jetstream()
        outcomes = await jetstream.pull_subscribe(
            BrokerConfig.confirmed, stream=BrokerConfig.stream.name
        )
        relay = await create_subprocess_exec(
            str(Path(executable).with_name("faststream")),
            "run",
            "src.entrypoints.outbox:app",
            env={**environ, "PAPILIO_CONFIG": str(config_file)},
        )

        async def stop_relay() -> None:
            if relay.returncode is None:
                relay.terminate()
                try:
                    await wait_for(relay.wait(), timeout=5)
                except TimeoutError:
                    relay.kill()
                    await relay.wait()

        stack.push_async_callback(stop_relay)
        try:
            await wait_for(started.wait(), timeout=8)
            if callback_wins:
                signature = digest(
                    webhook_key.get_secret_value().encode(),
                    orjson.dumps(notice, option=orjson.OPT_SORT_KEYS),
                    "sha512",
                ).hex()
                delivered = await client.post(
                    f"/hooks/crypto/nowpayments/{gateway_id}",
                    json=notice,
                    headers={"x-nowpayments-sig": signature},
                )
                assert delivered.status_code == 200, delivered.text
        finally:
            release.set()

        async with timeout(12):
            while True:
                (message,) = await outcomes.fetch(1, timeout=10)
                await message.ack()
                if loads(message.data) == {"payment_id": issued.id}:
                    break
        stored = await client.get(detail)
        assert stored.status_code == 200, stored.text
        output = stored.json()["data"]
        assert output["payment_ref"] == ref
        assert output["status"] == "confirmed"
        assert api_key.get_secret_value() not in stored.text

        duplicate = await jetstream.publish(
            BrokerConfig.verification_requested, orjson.dumps(event)
        )
        async with timeout(5):
            while True:
                info = await jetstream.consumer_info(
                    duplicate.stream, BrokerConfig.verification_durable
                )
                if (
                    info.ack_floor is not None
                    and info.ack_floor.stream_seq >= duplicate.seq
                ):
                    break
                await sleep(0.05)
        with pytest.raises(NatsTimeout):
            await outcomes.fetch(1, timeout=1)


@pytest.mark.parametrize("kind", [GatewayKind.NOWPAYMENTS])
@pytest.mark.parametrize(
    ("http_status", "change", "expected"),
    [
        (404, {}, VerifyStatus.NOT_FOUND),
        (429, {}, VerifyStatus.UNAVAILABLE),
        (200, {"invoice_id": "another"}, VerifyStatus.MISMATCH),
        (200, {"payment_id": "5745459420"}, VerifyStatus.MISMATCH),
        (200, {"price_amount": "12.35"}, VerifyStatus.MISMATCH),
        (200, {"price_currency": "eur"}, VerifyStatus.MISMATCH),
        (200, {"payment_status": "confirming"}, VerifyStatus.OBSERVED),
        (200, {"actually_paid": None}, VerifyStatus.INCOMPLETE),
        (
            200,
            {"actually_paid": "0.01234567890123456788"},
            VerifyStatus.INCOMPLETE,
        ),
    ],
)
async def test_unconfirmed_observations(
    app: FastAPI,
    issued: PaymentModel,
    webhook_key: SecretStr,
    monkeypatch: pytest.MonkeyPatch,
    http_status: int,
    change: dict[str, str | None],
    expected: VerifyStatus,
) -> None:
    notice = {
        "payment_id": "5745459419",
        "invoice_id": issued.invoice_ref,
        "payment_status": "finished",
        "price_amount": str(issued.quote_amount),
        "price_currency": "usd",
        "pay_amount": "0.01234567890123456789",
        "actually_paid": "0.01234567890123456789",
        **change,
    }

    async def get(
        self: NowPaymentsClient, path: str, *, headers: dict[str, str]
    ) -> Response:
        assert UnitOfWork.current() is None
        return Response(http_status, json=notice)

    monkeypatch.setattr(NowPaymentsClient, "get", get)
    container = cast(AsyncContainer, app.state.dishka_container)
    verify = await container.get(INowPaymentsVerifyService)
    result = await verify.verify(issued.id, "5745459419")
    assert result.status is expected
    async with container() as scope:
        payments = await scope.get(IPaymentService)
        stored = await payments.get_by_id(issued.id)
    assert result.payment.status is stored.status is PaymentStatus.PENDING
    assert stored.payment_ref is None
