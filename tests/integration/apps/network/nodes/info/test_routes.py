"""Read live Node snapshots from the panel."""

from asyncio import Event, create_task, gather, wait_for
from collections.abc import Sequence
from datetime import UTC, datetime
from typing import cast

import grpc
import pytest
import trustme
from dishka import AsyncContainer
from fastapi import FastAPI
from google.protobuf.empty_pb2 import Empty
from grpc import aio
from httpx import AsyncClient

from src.apps.core.access.roles.app.interfaces.services import IRoleService
from src.apps.core.access.roles.domain.dtos.crud import RoleCreate
from src.apps.core.access.users.app.interfaces.writes import IUserCreateService
from src.apps.core.access.users.domain.dtos.crud import UserCreate
from src.apps.network.nodes.info.domain.enums.status import InfoStatus
from src.apps.network.nodes.info.domain.models.host import HostInfo, InfoResult
from src.apps.network.nodes.info.infra.grpc.host import InfoGateway
from src.apps.network.nodes.info.infra.grpc.v1 import host_pb2, host_pb2_grpc
from src.apps.network.nodes.registry.domain.models.db import NodeModel
from src.apps.network.nodes.registry.infra.pg.repositories.crud import (
    NodeRepository,
)

pytestmark = pytest.mark.integration
PASSWORD = "isolated-node-info-test-password"
KEY = "node-info-test-key"


class HostServer(host_pb2_grpc.HostServiceServicer):
    def __init__(self) -> None:
        self.calls = 0
        self.failure: grpc.StatusCode | None = None

    async def GetSystemStats(
        self, request: Empty, context: aio.ServicerContext
    ) -> host_pb2.SystemSnapshot:
        self.calls += 1
        if ("x-api-key", KEY) not in tuple(
            context.invocation_metadata() or ()
        ):
            await context.abort(grpc.StatusCode.UNAUTHENTICATED)
        if self.failure is not None:
            await context.abort(self.failure)
        snapshot = host_pb2.SystemSnapshot(
            uptime_seconds=0,
            logical_cpu_count=4,
            cpu=host_pb2.CPUSnapshot(
                busy_percent=14.5, steal_percent=0, window_milliseconds=1000
            ),
            memory=host_pb2.MemorySnapshot(
                total_bytes=1024, available_bytes=0
            ),
            network=host_pb2.NetworkSnapshot(
                rx_bytes_per_second=0, tx_bytes_per_second=2500
            ),
        )
        snapshot.cpu.observed_at.FromDatetime(datetime(2026, 1, 1, tzinfo=UTC))
        return snapshot


@pytest.fixture
async def headers(
    app: FastAPI, client: AsyncClient, mobile: str
) -> dict[str, str]:
    container = cast(AsyncContainer, app.state.dishka_container)
    async with container() as scope:
        roles = await scope.get(IRoleService)
        role = await roles.create(
            RoleCreate(key=f"node-info-{mobile[-3:]}", title="Node info")
        )
        users = await scope.get(IUserCreateService)
        admin = await users.create(
            UserCreate(
                first_name="Node",
                last_name="Admin",
                mobile=mobile,
                role_id=role.id,
                password=PASSWORD,
            ),
            super_admin=True,
        )
    login = await client.post(
        "/admin/auth/tokens",
        json={"mobile": admin.mobile, "password": PASSWORD},
    )
    assert login.status_code == 200, login.text
    return {"Authorization": f"Bearer {login.json()['data']['access_token']}"}


@pytest.mark.parametrize("mobile", ["09120000174"])
async def test_info(client: AsyncClient, headers: dict[str, str]) -> None:
    ca = trustme.CA()
    cert = ca.issue_cert("127.0.0.1")
    key_pair = (cert.private_key_pem.bytes(), cert.cert_chain_pems[0].bytes())
    server = aio.server()
    host = HostServer()
    host_pb2_grpc.add_HostServiceServicer_to_server(host, server)
    port = server.add_secure_port(
        "127.0.0.1:0", grpc.ssl_server_credentials([key_pair])
    )
    await server.start()
    try:
        created = await client.post(
            "/admin/nodes",
            headers=headers,
            json={
                "name": "Info test",
                "address": "127.0.0.1",
                "port": port,
                "ca_pem": ca.cert_pem.bytes().decode(),
            },
        )
        assert created.status_code == 201, created.text
        id = created.json()["data"]["id"]
        path = f"/admin/nodes/{id}"
        url = f"{path}/info"
        assert (await client.get(url)).status_code == 401
        result = await client.get(url, headers=headers)
        assert result.status_code == 400, result.text
        assert result.json()["error"]["message_code"] == "node_key_unavailable"
        assert host.calls == 0

        updated = await client.patch(
            path, headers=headers, json={"api_key": KEY}
        )
        assert updated.status_code == 200, updated.text
        result = await client.get(url, headers=headers)
        assert result.status_code == 200, result.text
        assert result.headers["Cache-Control"] == "no-store"
        body = result.json()
        assert "status_code" not in body
        data = body["data"]
        assert data["node_id"] == id
        assert data["logical_cpu_count"] == 4
        assert data["uptime_seconds"] == 0
        assert (
            datetime.fromisoformat(data["received_at"]).utcoffset() is not None
        )
        assert data["cpu"] == {
            "busy_percent": 14.5,
            "steal_percent": 0.0,
            "window_milliseconds": 1000,
            "observed_at": "2026-01-01T00:00:00Z",
        }
        assert data["memory"]["available_bytes"] == 0
        assert data["memory"]["used_bytes"] is None
        assert data["storage"] is None
        assert data["network"]["rx_bytes_per_second"] == 0
        assert data["network"]["tx_bytes_per_second"] == 2500
        assert host.calls == 1

        host.failure = grpc.StatusCode.DEADLINE_EXCEEDED
        result = await client.get(url, headers=headers)
        assert result.status_code == 504, result.text
        assert result.json()["error"]["message_code"] == "node_info_timeout"
        assert "data" not in result.json()

        updated = await client.patch(
            path, headers=headers, json={"api_key": "wrong-key"}
        )
        assert updated.status_code == 200, updated.text
        result = await client.get(url, headers=headers)
        assert result.status_code == 502, result.text
        assert result.json()["error"]["message_code"] == "node_info_rejected"

        updated = await client.patch(
            path, headers=headers, json={"is_enabled": False}
        )
        assert updated.status_code == 200, updated.text
        result = await client.get(url, headers=headers)
        assert result.status_code == 400, result.text
        assert result.json()["error"]["message_code"] == "node_disabled"
        assert host.calls == 3
    finally:
        await server.stop(grace=None)


@pytest.mark.parametrize("mobile", ["09120000175"])
async def test_info_batch(
    client: AsyncClient,
    headers: dict[str, str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    url = "/admin/nodes/info"
    denied = await client.get(url, params={"ids": [1]})
    assert denied.status_code == 401, denied.text
    invalid = await client.get(
        url, headers=headers, params={"ids": list(range(1, 22))}
    )
    assert invalid.status_code == 422, invalid.text

    created = await gather(
        *(
            client.post(
                "/admin/nodes",
                headers=headers,
                json={
                    "name": label,
                    "address": f"{label}.example.net",
                    "port": 8443,
                    "is_enabled": label != "disabled",
                },
            )
            for label in ("first", "second", "disabled", "slow")
        )
    )
    assert all(result.status_code == 201 for result in created)
    first, second, disabled, slow = [
        result.json()["data"]["id"] for result in created
    ]
    missing = 999999
    selected = [second, missing, disabled, first, second, slow]
    reads: list[tuple[int, ...]] = []
    calls: list[int] = []
    entered, release = Event(), Event()
    get_by_ids = NodeRepository.get_by_ids

    async def lookup(
        self: NodeRepository, ids: Sequence[int]
    ) -> Sequence[NodeModel]:
        reads.append(tuple(ids))
        rows = await get_by_ids(self, ids)
        return rows

    async def read(self: InfoGateway, node: NodeModel) -> InfoResult:
        calls.append(node.id)
        if len(calls) == 3:
            entered.set()
        await release.wait()
        if node.id == slow:
            result = InfoResult(InfoStatus.TIMEOUT)
        else:
            result = InfoResult(
                InfoStatus.OK,
                HostInfo(
                    node.id, datetime.now(UTC), 0, 4, None, None, None, None
                ),
            )
        return result

    monkeypatch.setattr(NodeRepository, "get_by_ids", lookup)
    monkeypatch.setattr(InfoGateway, "read", read)
    in_flight = create_task(
        client.get(url, headers=headers, params={"ids": selected})
    )
    try:
        await wait_for(entered.wait(), timeout=5)
        assert reads == [(second, missing, disabled, first, slow)]
        assert set(calls) == {first, second, slow}
    finally:
        release.set()
        response = await wait_for(in_flight, timeout=5)
    assert response.status_code == 200, response.text
    assert response.headers["Cache-Control"] == "no-store"
    payload = response.json()
    assert [row["node_id"] for row in payload["data"]] == [
        second,
        first,
        second,
    ]
    assert [
        (error["loc"], error["input"], error["message_code"])
        for error in payload["errors"]
    ] == [
        (["ids", 1], missing, "node_not_found"),
        (["ids", 2], disabled, "node_disabled"),
        (["ids", 5], slow, "node_info_timeout"),
    ]

    failed = await client.get(
        url, headers=headers, params={"ids": [missing, slow]}
    )
    assert failed.status_code == 400, failed.text
    assert "data" not in failed.json()
    errors = failed.json()["error"]["errors"]
    assert [error["loc"] for error in errors] == [["ids", 0], ["ids", 1]]
