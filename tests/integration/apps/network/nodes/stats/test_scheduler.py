"""Exercise collection and retention through the native Scheduler."""

from asyncio import Event, create_task, wait_for
from collections.abc import Sequence
from contextlib import AsyncExitStack
from datetime import UTC, datetime, timedelta
from os import environ
from typing import cast
from uuid import uuid4

import pytest
from dishka import AsyncContainer
from fastapi import FastAPI
from papilio.infra.db.tools.decorators import transactional
from pydantic import SecretStr
from taskiq.receiver import Receiver

from src.apps.network.nodes.info.domain.enums.status import InfoStatus
from src.apps.network.nodes.info.domain.models.host import (
    Cpu,
    HostInfo,
    InfoResult,
)
from src.apps.network.nodes.info.infra.grpc.host import InfoGateway
from src.apps.network.nodes.registry.app.services.archive import (
    NodeArchiveService,
)
from src.apps.network.nodes.registry.app.services.crud import NodeWriteService
from src.apps.network.nodes.registry.domain.dtos.crud import NodeCreate
from src.apps.network.nodes.registry.domain.models.db import NodeModel
from src.apps.network.nodes.stats.app.helpers.chart import ChartBuilder
from src.apps.network.nodes.stats.app.interfaces.repositories import (
    IStatsRepository,
)
from src.apps.network.nodes.stats.app.pipelines import collect
from src.apps.network.nodes.stats.app.services import prune
from src.apps.network.nodes.stats.domain.enums.period import Period
from src.apps.network.nodes.stats.domain.models.chart import Window
from src.apps.network.nodes.stats.domain.models.db import StatModel
from src.apps.network.nodes.stats.infra.broker.config import BrokerConfig
from src.bootstrap.scheduler import create_scheduler
from src.settings.config import CoreSettings, NatsConfig, SchedulerConfig

pytestmark = pytest.mark.integration


@transactional
async def store(repo: IStatsRepository, data: Sequence[StatModel]) -> None:
    await repo.save(data)


@pytest.mark.usefixtures("client")
async def test_stats_schedule(
    app: FastAPI, pg: CoreSettings, monkeypatch: pytest.MonkeyPatch
) -> None:
    nats = environ.get("PAPILIOVPN_TEST_NATS_URL")
    if nats is None:
        pytest.skip("Set PAPILIOVPN_TEST_NATS_URL to the isolated JetStream")

    now = datetime.now(UTC).replace(minute=17, second=0, microsecond=0)
    monkeypatch.setattr(collect, "utc_now", lambda: now)
    monkeypatch.setattr(prune, "utc_now", lambda: now)
    window = ChartBuilder.window(Period.WEEK, now)
    cutoff = window.start
    before = cutoff - timedelta(minutes=5)
    container = cast(AsyncContainer, app.state.dishka_container)
    async with container() as scope:
        nodes = await scope.get(NodeWriteService)
        ready = await nodes.create(
            NodeCreate(
                name="Chart ready",
                address="chart-ready.example.net",
                port=8443,
                api_key=SecretStr("isolated-node-key"),
            )
        )
        late = await nodes.create(
            NodeCreate(
                name="Chart late",
                address="chart-late.example.net",
                port=8443,
                api_key=SecretStr("isolated-node-key"),
            )
        )
        retired = await nodes.create(
            NodeCreate(
                name="Chart archived",
                address="chart-archived.example.net",
                port=8443,
                api_key=SecretStr("isolated-node-key"),
            )
        )
        archive = await scope.get(NodeArchiveService)
        await archive.archive(retired.id)
        repo = await scope.get(IStatsRepository)
        await store(
            repo,
            [
                StatModel(
                    node_id=ready.id,
                    connection_revision=1,
                    bucket_at=at,
                    received_at=at,
                    status=InfoStatus.OK,
                    cpu_percent=1,
                )
                for at in (before, cutoff)
            ],
        )

    entered, release = Event(), Event()
    calls: list[int] = []
    retired_calls: list[int] = []

    async def probe(self: InfoGateway, node: NodeModel) -> InfoResult:
        if node.id == retired.id:
            retired_calls.append(node.id)
        if node.id in (ready.id, late.id):
            calls.append(node.id)
            if len(calls) == 2:
                entered.set()
            await release.wait()
        result = InfoResult(InfoStatus.TIMEOUT)
        if node.id == ready.id:
            result = InfoResult(
                InfoStatus.OK,
                HostInfo(
                    node.id,
                    now,
                    None,
                    4,
                    Cpu(0, None, 1000, now),
                    None,
                    None,
                    None,
                ),
            )
        return result

    monkeypatch.setattr(InfoGateway, "read", probe)
    suffix = uuid4().hex
    settings = pg.model_copy(
        update={
            "nats": NatsConfig(servers=[nats]),
            "scheduler": SchedulerConfig(
                stream=f"node_stats_{suffix}",
                subject=f"node.stats.{suffix}",
                durable=f"node_stats_{suffix}",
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
        schedules = {
            item.task_name: item for item in await source.get_schedules()
        }
        sample = schedules[BrokerConfig.collect_task]
        expiry = schedules[BrokerConfig.prune_task]
        assert sample.interval == 60
        assert expiry.interval == 3600
        messages = broker.listen()
        stack.push_async_callback(messages.aclose)
        receiver = Receiver(broker, run_startup=False, max_async_tasks=1)
        await beat.on_ready(source, sample)
        task = await wait_for(anext(messages), timeout=5)
        worker = create_task(receiver.callback(task))
        try:
            await wait_for(entered.wait(), timeout=5)
        finally:
            release.set()
            await wait_for(worker, timeout=5)

        await beat.on_ready(source, sample)
        task = await wait_for(anext(messages), timeout=5)
        await wait_for(receiver.callback(task), timeout=5)
        await beat.on_ready(source, expiry)
        task = await wait_for(anext(messages), timeout=5)
        await wait_for(receiver.callback(task), timeout=5)

    assert sorted(calls) == sorted([ready.id, late.id])
    assert not retired_calls
    since = Window(Period.WEEK, before, now + timedelta(seconds=1), 3600)
    async with container() as scope:
        repo = await scope.get(IStatsRepository)
        retained = await repo.read(ready.id, since)
        failed = await repo.read(late.id, since)
    assert [row.bucket_at for row in retained] == [
        cutoff,
        ChartBuilder.bucket(now, 300),
    ]
    assert retained[-1].cpu_percent == 0
    [missed] = failed
    assert missed.status is InfoStatus.TIMEOUT
    assert missed.received_at is None
    assert missed.cpu_percent is None
