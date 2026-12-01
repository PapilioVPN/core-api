"""Run periodic Node health through the native Scheduler and its worker."""

from asyncio import Event, create_task, wait_for
from contextlib import AsyncExitStack
from os import environ
from typing import cast
from uuid import uuid4

import pytest
from dishka import AsyncContainer
from fastapi import FastAPI
from pydantic import SecretStr
from taskiq.receiver import Receiver

from src.apps.network.nodes.health.app.services.read import HealthService
from src.apps.network.nodes.health.domain.enums.status import HealthStatus
from src.apps.network.nodes.health.domain.models.check import HealthTarget
from src.apps.network.nodes.health.infra.grpc.health import HealthGateway
from src.apps.network.nodes.registry.app.services.archive import (
    NodeArchiveService,
)
from src.apps.network.nodes.registry.app.services.crud import NodeWriteService
from src.apps.network.nodes.registry.domain.dtos.crud import NodeCreate
from src.bootstrap.scheduler import create_scheduler
from src.settings.config import CoreSettings, NatsConfig, SchedulerConfig

pytestmark = pytest.mark.integration
TASK = "network.nodes.health.refresh.v1"


@pytest.mark.usefixtures("client")
async def test_refresh(
    app: FastAPI, pg: CoreSettings, monkeypatch: pytest.MonkeyPatch
) -> None:
    url = environ.get("PAPILIOVPN_TEST_NATS_URL")
    if url is None:
        pytest.skip("Set PAPILIOVPN_TEST_NATS_URL to the isolated JetStream")

    container = cast(AsyncContainer, app.state.dishka_container)
    ids = []
    async with container() as scope:
        nodes = await scope.get(NodeWriteService)
        for index in range(6):
            ids.append(
                await nodes.create(
                    NodeCreate(
                        name=f"Scheduled {index}",
                        address=f"scheduled-{index}.example.net",
                        port=9443,
                        is_enabled=index != 3,
                        api_key=SecretStr("isolated-node-key")
                        if index != 4
                        else None,
                    )
                )
            )
        archive = await scope.get(NodeArchiveService)
        await archive.archive(ids[-1].id)
    selected = [node.id for node in ids]
    called: list[int] = []
    entered, release = Event(), Event()

    async def probe(
        self: HealthGateway, target: HealthTarget
    ) -> HealthStatus | None:
        called.append(target.id)
        if len(called) == 2:
            entered.set()
        await release.wait()
        return {
            selected[0]: HealthStatus.REACHABLE,
            selected[1]: None,
            selected[2]: HealthStatus.UNAVAILABLE,
        }[target.id]

    monkeypatch.setattr(HealthGateway, "check", probe)
    suffix = uuid4().hex
    settings = pg.model_copy(
        update={
            "nats": NatsConfig(servers=[url]),
            "scheduler": SchedulerConfig(
                stream=f"node_health_{suffix}",
                subject=f"node.health.{suffix}",
                durable=f"node_health_{suffix}",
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
            if item.task_name == TASK
        ]
        assert schedule.interval == 60
        assert schedule.kwargs["policy"]["limit"] == 16

        schedule = schedule.model_copy(
            update={"kwargs": {"policy": {"limit": 2, "cooldown_seconds": 60}}}
        )
        messages = broker.listen()
        stack.push_async_callback(messages.aclose)
        receiver = Receiver(broker, run_startup=False, max_async_tasks=1)
        await beat.on_ready(source, schedule)
        task = await wait_for(anext(messages), timeout=5)
        worker = create_task(receiver.callback(task))
        try:
            await wait_for(entered.wait(), timeout=5)
            assert set(called) == set(selected[:2])
        finally:
            release.set()
            await wait_for(worker, timeout=5)

        for _ in range(2):
            await beat.on_ready(source, schedule)
            task = await wait_for(anext(messages), timeout=5)
            await wait_for(receiver.callback(task), timeout=5)

    assert set(called) == set(selected[:3])
    assert len(called) == 3
    async with container() as scope:
        health = await scope.get(HealthService)
        statuses = [(await health.get(id)).status.value for id in selected]
    assert statuses == [
        "reachable",
        "unchecked",
        "unavailable",
        "unchecked",
        "unchecked",
        "unchecked",
    ]
