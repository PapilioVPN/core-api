"""Verify Plisio payments through the native schedule and worker."""

from asyncio import Event, create_task, wait_for
from contextlib import AsyncExitStack
from datetime import timedelta
from decimal import Decimal
from hmac import digest
from json import loads
from os import environ
from typing import cast
from uuid import uuid4

import orjson
import pytest
from dishka import AsyncContainer
from fastapi import FastAPI
from httpx import AsyncClient, Response
from papilio.infra.db.transaction import transaction
from papilio.infra.db.uow import PGUnitOfWork
from papilio.utils.dates import utc_now
from pydantic import SecretStr
from sqlalchemy import insert, select
from sqlmodel import col
from taskiq.receiver import Receiver

from src.apps.finance.crypto.gateways.domain.enums.kind import GatewayKind
from src.apps.finance.crypto.payments.app.pipelines.verify import (
    VerifyPipeline,
)
from src.apps.finance.crypto.payments.domain.dtos.verify import VerifyPolicy
from src.apps.finance.crypto.payments.domain.enums.status import PaymentStatus
from src.apps.finance.crypto.payments.infra.broker.config import BrokerConfig
from src.apps.finance.crypto.payments.infra.pg.tables import CryptoPaymentTable
from src.apps.finance.crypto.payments.infra.plisio.client import PlisioClient
from src.bootstrap.outbox import pending
from src.bootstrap.scheduler import create_scheduler
from src.settings.config import CoreSettings, NatsConfig, SchedulerConfig

pytestmark = pytest.mark.integration


async def issue(
    container: AsyncContainer, gateway_id: int, refs: list[str]
) -> tuple[int, ...]:
    created = utc_now() - timedelta(minutes=5)
    table = CryptoPaymentTable
    async with container() as scope:
        uow = await scope.get(PGUnitOfWork)
        async with transaction():
            result = await uow.execute(
                insert(table)
                .values(
                    [
                        {
                            "gateway_id": gateway_id,
                            "amount": 1_000_000,
                            "quote_amount": Decimal("12.34"),
                            "quote_currency": "USD",
                            "description": "Reconciliation fixture",
                            "status": PaymentStatus.PENDING,
                            "invoice_ref": ref,
                            "created_at": created,
                            "updated_at": created,
                        }
                        for ref in refs
                    ]
                )
                .returning(col(table.id))
            )
            ids = tuple(result.scalars())
    return ids


async def test_plisio_selects_a_bounded_batch_and_rotates_pending(
    app: FastAPI, gateway_ids: dict[GatewayKind, int]
) -> None:
    container = cast(AsyncContainer, app.state.dishka_container)
    ids = await issue(
        container,
        gateway_ids[GatewayKind.PLISIO],
        [uuid4().hex for _ in range(102)],
    )
    await issue(container, gateway_ids[GatewayKind.NOWPAYMENTS], [uuid4().hex])
    pipeline = await container.get(VerifyPipeline)
    policy = VerifyPolicy(limit=100, workers=4, window_minutes=1440)
    first = await pipeline.plan(policy)
    second = await pipeline.plan(policy)
    assert [len(work.ids) for work in first] == [25, 25, 25, 25]
    assert tuple(id for work in first for id in work.ids) == ids[:100]
    assert tuple(id for work in second for id in work.ids) == ids[100:]


@pytest.mark.parametrize("kind", [GatewayKind.PLISIO])
async def test_plisio_schedule_confirms_and_races_with_callback(
    app: FastAPI,
    client: AsyncClient,
    pg: CoreSettings,
    gateway_ids: dict[GatewayKind, int],
    webhook_key: SecretStr,
    kind: GatewayKind,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    nats = environ.get("PAPILIOVPN_TEST_NATS_URL")
    if nats is None:
        pytest.skip("Set PAPILIOVPN_TEST_NATS_URL to the isolated JetStream")

    container = cast(AsyncContainer, app.state.dishka_container)
    gateway = gateway_ids[kind]
    refs = [uuid4().hex for _ in range(4)]
    ids = await issue(container, gateway, refs)
    started, release = Event(), Event()
    called = set()

    async def get(
        self: PlisioClient, path: str, *, params: dict[str, str]
    ) -> Response:
        assert params["api_key"] == webhook_key.get_secret_value()
        prefix, ref = path.rsplit("/", 1)
        assert prefix == "/operations"
        called.add(ref)
        if ref == refs[1]:
            started.set()
            await release.wait()
        if ref == refs[2]:
            return Response(429)
        return Response(
            200,
            json={
                "status": "success",
                "data": {
                    "type": "invoice",
                    "status": "completed",
                    "id": ref,
                    "params": {
                        "source_amount": "12.35"
                        if ref == refs[3]
                        else "12.34",
                        "source_currency": "USD",
                    },
                },
            },
        )

    monkeypatch.setattr(PlisioClient, "get", get)
    signed = {
        "txn_id": refs[1],
        "ipn_type": "invoice",
        "status": "completed",
        "source_amount": "12.34",
        "source_currency": "USD",
    }
    signed["verify_hash"] = digest(
        webhook_key.get_secret_value().encode(), orjson.dumps(signed), "sha1"
    ).hex()

    suffix = uuid4().hex
    settings = pg.model_copy(
        update={
            "nats": NatsConfig(servers=[nats]),
            "scheduler": SchedulerConfig(
                stream=f"plisio_{suffix}",
                subject=f"plisio.verify.{suffix}",
                durable=f"plisio_{suffix}",
            ),
        }
    )
    broker, beat = create_scheduler(settings)
    broker.is_worker_process = True
    async with AsyncExitStack() as stack:
        stack.push_async_callback(broker.shutdown)
        await broker.startup()
        source = beat.sources[0]
        await source.startup()
        stack.push_async_callback(source.shutdown)
        [schedule] = [
            item
            for item in await source.get_schedules()
            if item.task_name == BrokerConfig.verify_task
        ]
        assert schedule.interval == 60
        assert schedule.kwargs["policy"]["limit"] == 100
        messages = broker.listen()
        stack.push_async_callback(messages.aclose)
        receiver = Receiver(broker, run_startup=False, max_async_tasks=1)
        await beat.on_ready(source, schedule)
        task = await wait_for(anext(messages), timeout=4)
        await wait_for(receiver.callback(task), timeout=4)
        task = await wait_for(anext(messages), timeout=4)
        worker = create_task(receiver.callback(task))
        try:
            await wait_for(started.wait(), timeout=4)
            callback = await client.post(
                f"/hooks/crypto/plisio/{gateway}", json=signed
            )
            assert callback.status_code == 200
        finally:
            release.set()
            await wait_for(worker, timeout=4)

    assert called == set(refs)
    async with container() as scope:
        uow = await scope.get(PGUnitOfWork)
        table = CryptoPaymentTable
        results = await uow.execute(
            select(table).where(col(table.id).in_(ids)).order_by(col(table.id))
        )
        stored = list(results.scalars())
        events = await uow.execute(
            select(pending.c.payload).where(
                pending.c.queue == BrokerConfig.confirmed
            )
        )
        payloads = [loads(event)["event"] for event in events.scalars()]
    assert [row.status for row in stored] == [
        PaymentStatus.CONFIRMED,
        PaymentStatus.CONFIRMED,
        PaymentStatus.PENDING,
        PaymentStatus.PENDING,
    ]
    assert [row.payment_ref for row in stored] == [*refs[:2], None, None]
    assert [payloads.count({"payment_id": id}) for id in ids] == [1, 1, 0, 0]
