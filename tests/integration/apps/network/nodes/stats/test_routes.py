"""Read a managed node's chart with native authorization and PostgreSQL."""

from collections.abc import Sequence
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import cast

import pytest
from dishka import AsyncContainer
from fastapi import FastAPI
from httpx import AsyncClient
from papilio.infra.db.tools.decorators import transactional

from src.apps.core.access.roles.app.interfaces.services import IRoleService
from src.apps.core.access.roles.domain.dtos.crud import RoleCreate
from src.apps.core.access.users.app.interfaces.writes import IUserCreateService
from src.apps.core.access.users.domain.dtos.crud import UserCreate
from src.apps.network.nodes.info.domain.enums.status import InfoStatus
from src.apps.network.nodes.stats.app.interfaces.repositories import (
    IStatsRepository,
)
from src.apps.network.nodes.stats.app.services import chart
from src.apps.network.nodes.stats.domain.models.db import StatModel

pytestmark = pytest.mark.integration
PASSWORD = "isolated-node-history-test-password"


@pytest.fixture
async def headers(app: FastAPI, client: AsyncClient) -> dict[str, str]:
    container = cast(AsyncContainer, app.state.dishka_container)
    async with container() as scope:
        roles = await scope.get(IRoleService)
        role = await roles.create(
            RoleCreate(key="node-stats", title="Node stats")
        )
        users = await scope.get(IUserCreateService)
        await users.create(
            UserCreate(
                first_name="Node",
                last_name="Admin",
                mobile="09120000176",
                role_id=role.id,
                password=PASSWORD,
            ),
            super_admin=True,
        )
    login = await client.post(
        "/admin/auth/tokens",
        json={"mobile": "09120000176", "password": PASSWORD},
    )
    assert login.status_code == 200, login.text
    return {"Authorization": f"Bearer {login.json()['data']['access_token']}"}


@transactional
async def store(
    repo: IStatsRepository, rows: Sequence[StatModel]
) -> Sequence[StatModel]:
    saved = await repo.save(rows)
    return saved


async def test_stats(
    app: FastAPI,
    client: AsyncClient,
    headers: dict[str, str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    created = await client.post(
        "/admin/nodes",
        headers=headers,
        json={
            "name": "History",
            "address": "history.example.net",
            "port": 8443,
        },
    )
    assert created.status_code == 201, created.text
    id = created.json()["data"]["id"]
    url = f"/admin/nodes/{id}/stats"
    assert (await client.get(url)).status_code == 401
    empty = await client.get(url, headers=headers)
    assert empty.status_code == 200, empty.text
    initial = empty.json()
    assert initial["data"] == []
    assert initial["meta"]["point_count"] == 0
    assert initial["meta"]["last_sample_at"] is None
    assert initial["meta"]["summary"]["cpu_percent"]["average"] is None
    assert (
        await client.get(url, headers=headers, params={"type": "year"})
    ).status_code == 422
    assert (
        await client.get("/admin/nodes/99999999/stats", headers=headers)
    ).status_code == 404

    start = datetime(2026, 1, 1, 11, tzinfo=UTC)
    now = start + timedelta(minutes=13)
    monkeypatch.setattr(chart, "utc_now", lambda: now)
    rows = [
        StatModel(
            node_id=id,
            connection_revision=1,
            bucket_at=start,
            received_at=start + timedelta(seconds=2),
            status=InfoStatus.OK,
            cpu_percent=0,
            memory_used_bytes=Decimal(0),
            memory_total_bytes=Decimal(4096),
            disk_used_bytes=Decimal(128),
            disk_total_bytes=Decimal(256),
            rx_bytes_per_second=Decimal(0),
            tx_bytes_per_second=Decimal(1),
        ),
        StatModel(
            node_id=id,
            connection_revision=1,
            bucket_at=start + timedelta(minutes=5),
            received_at=start + timedelta(minutes=5, seconds=2),
            status=InfoStatus.OK,
            cpu_percent=60,
            rx_bytes_per_second=Decimal(9007199254740993),
        ),
        StatModel(
            node_id=id,
            connection_revision=1,
            bucket_at=start + timedelta(minutes=10),
            status=InfoStatus.TIMEOUT,
        ),
    ]
    container = cast(AsyncContainer, app.state.dishka_container)
    async with container() as scope:
        repo = await scope.get(IStatsRepository)
        saved = await store(repo, rows)
        repeated = await store(repo, rows)
    assert len(saved) == 3 and not repeated

    daily = await client.get(url, headers=headers, params={"type": "24h"})
    assert daily.status_code == 200, daily.text
    body = daily.json()
    assert [point["coverage"] for point in body["data"]] == [
        "complete",
        "partial",
        "missing",
    ]
    assert body["data"][0]["metrics"]["memory_percent"]["average"] == 0
    assert body["data"][2]["metrics"]["cpu_percent"]["average"] is None
    meta = body["meta"]
    assert meta["type"] == "24h"
    assert meta["from"] == "2025-12-31T11:10:00Z"
    assert meta["to"] == "2026-01-01T11:13:00Z"
    assert meta["interval_seconds"] == 300
    assert meta["point_count"] == 3
    assert meta["first_sample_at"] == "2026-01-01T11:00:02Z"
    assert meta["last_sample_at"] == "2026-01-01T11:05:02Z"
    assert meta["is_last_bucket_closed"] is False
    assert meta["summary"]["cpu_percent"] == {
        "average": 30,
        "peak": 60,
        "sample_count": 2,
    }
    assert meta["summary"]["rx_bytes_per_second"]["peak"] == 9007199254740993

    weekly = await client.get(url, headers=headers, params={"type": "7d"})
    assert weekly.status_code == 200, weekly.text
    week = weekly.json()
    assert week["meta"]["interval_seconds"] == 3600
    assert week["meta"]["point_count"] == 1
    [point] = week["data"]
    assert point["timestamp"] == "2026-01-01T11:00:00Z"
    assert point["expected_sample_count"] == 3
    assert point["sample_count"] == 2
    assert point["coverage"] == "partial"
    assert point["metrics"]["cpu_percent"] == meta["summary"]["cpu_percent"]

    archived = await client.delete(f"/admin/nodes/{id}", headers=headers)
    assert archived.status_code == 200, archived.text
    history = await client.get(url, headers=headers, params={"type": "24h"})
    assert history.status_code == 200, history.text
    assert history.json() == body
