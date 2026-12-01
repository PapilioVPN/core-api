"""Verify the admin health flow over native TLS gRPC and PostgreSQL."""

from asyncio import Event, create_task, wait_for
from typing import cast

import grpc
import pytest
import trustme
from dishka import AsyncContainer
from fastapi import FastAPI
from grpc import aio
from grpc_health.v1 import health_pb2, health_pb2_grpc
from httpx import AsyncClient

from src.apps.core.access.roles.app.interfaces.services import IRoleService
from src.apps.core.access.roles.domain.dtos.crud import RoleCreate
from src.apps.core.access.users.app.interfaces.writes import IUserCreateService
from src.apps.core.access.users.domain.dtos.crud import UserCreate

pytestmark = pytest.mark.integration
PASSWORD = "isolated-node-health-test-password"
KEY = "node-health-test-key"


class HealthServer(health_pb2_grpc.HealthServicer):
    def __init__(self) -> None:
        self.status = health_pb2.HealthCheckResponse.SERVING
        self.entered = Event()
        self.resume = Event()
        self.resume.set()

    async def Check(
        self,
        request: health_pb2.HealthCheckRequest,
        context: aio.ServicerContext,
    ) -> health_pb2.HealthCheckResponse:
        metadata = tuple(context.invocation_metadata() or ())
        if ("x-api-key", KEY) not in metadata:
            await context.abort(grpc.StatusCode.UNAUTHENTICATED)
        assert request.service == ""
        self.entered.set()
        await self.resume.wait()
        return health_pb2.HealthCheckResponse(status=self.status)


@pytest.fixture
async def headers(app: FastAPI, client: AsyncClient) -> dict[str, str]:
    container = cast(AsyncContainer, app.state.dishka_container)
    async with container() as scope:
        roles = await scope.get(IRoleService)
        role = await roles.create(
            RoleCreate(key="node-health", title="Health")
        )
        users = await scope.get(IUserCreateService)
        admin = await users.create(
            UserCreate(
                first_name="Node",
                last_name="Admin",
                mobile="09120000173",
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


async def test_health(client: AsyncClient, headers: dict[str, str]) -> None:
    ca = trustme.CA()
    certificate = ca.issue_cert("127.0.0.1")
    credentials = grpc.ssl_server_credentials(
        [
            (
                certificate.private_key_pem.bytes(),
                certificate.cert_chain_pems[0].bytes(),
            )
        ]
    )
    server = aio.server()
    health = HealthServer()
    health_pb2_grpc.add_HealthServicer_to_server(health, server)
    port = server.add_secure_port("127.0.0.1:0", credentials)
    await server.start()
    try:
        registered = await client.post(
            "/admin/nodes",
            headers=headers,
            json={
                "name": "Health test",
                "address": "127.0.0.1",
                "port": port,
                "api_key": KEY,
                "ca_pem": ca.cert_pem.bytes().decode(),
            },
        )
        assert registered.status_code == 201, registered.text
        id = registered.json()["data"]["id"]
        path = f"/admin/nodes/{id}"
        url = f"{path}/health"
        assert (await client.get(url)).status_code == 401
        before = await client.get(url, headers=headers)
        assert before.status_code == 200, before.text
        assert before.json()["data"]["status"] == "unchecked"
        assert not health.entered.is_set()

        checked = await client.post(url, headers=headers)
        assert checked.status_code == 200, checked.text
        first = checked.json()["data"]
        assert first["node_id"] == id
        assert first["status"] == "reachable"
        assert first["last_seen_at"] == first["last_checked_at"]
        assert first["last_seen_at"] is not None

        health.status = health_pb2.HealthCheckResponse.NOT_SERVING
        checked = await client.post(url, headers=headers)
        assert checked.status_code == 200, checked.text
        failed = checked.json()["data"]
        assert failed["status"] == "unavailable"
        assert failed["last_seen_at"] == first["last_seen_at"]
        stored = await client.get(url, headers=headers)
        assert stored.json()["data"] == failed

        health.entered.clear()
        health.resume.clear()
        probe = create_task(client.post(url, headers=headers))
        try:
            await wait_for(health.entered.wait(), timeout=5)
            changed = await client.patch(
                path, headers=headers, json={"api_key": "wrong-node-key"}
            )
            assert changed.status_code == 200, changed.text
        finally:
            health.resume.set()
            checked = await probe

        assert checked.status_code == 409, checked.text
        stored = await client.get(url, headers=headers)
        assert stored.json()["data"]["status"] == "unchecked"

        checked = await client.post(url, headers=headers)
        assert checked.status_code == 200, checked.text
        assert checked.json()["data"]["status"] == "rejected"

        disabled = await client.patch(
            path, headers=headers, json={"is_enabled": False}
        )
        assert disabled.status_code == 200, disabled.text
        blocked = await client.post(url, headers=headers)
        assert blocked.status_code == 400, blocked.text
        assert blocked.json()["error"]["message_code"] == "node_disabled"

        updated = await client.patch(
            path, headers=headers, json={"is_enabled": True, "api_key": None}
        )
        assert updated.status_code == 200, updated.text
        blocked = await client.post(url, headers=headers)
        assert blocked.status_code == 400, blocked.text
        assert (
            blocked.json()["error"]["message_code"] == "node_key_unavailable"
        )
    finally:
        await server.stop(grace=None)
