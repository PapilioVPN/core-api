"""Read the selected Node's live HostService snapshot from the panel."""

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
from src.apps.network.nodes.info.infra.grpc.v1 import host_pb2, host_pb2_grpc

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
async def headers(app: FastAPI, client: AsyncClient) -> dict[str, str]:
    container = cast(AsyncContainer, app.state.dishka_container)
    async with container() as scope:
        roles = await scope.get(IRoleService)
        role = await roles.create(
            RoleCreate(key="node-info", title="Node info")
        )
        users = await scope.get(IUserCreateService)
        admin = await users.create(
            UserCreate(
                first_name="Node",
                last_name="Admin",
                mobile="09120000174",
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
