"""Read one Xray instance through the panel and native TLS gRPC."""

from datetime import UTC, datetime
from typing import cast

import grpc
import pytest
import trustme
from dishka import AsyncContainer
from fastapi import FastAPI
from grpc import aio
from httpx import AsyncClient
from papilio.infra.db.uow import PGUnitOfWork

from src.apps.core.access.roles.app.interfaces.services import IRoleService
from src.apps.core.access.roles.domain.dtos.crud import RoleCreate
from src.apps.core.access.users.app.interfaces.writes import IUserCreateService
from src.apps.core.access.users.domain.dtos.crud import UserCreate
from src.apps.network.nodes.registry.domain.models.db import NodeModel
from src.apps.network.xray.instances.domain.models.status import StatusResult
from src.apps.network.xray.instances.infra.grpc.client import XrayGateway
from src.apps.network.xray.instances.infra.grpc.v1 import (
    instances_pb2,
    instances_pb2_grpc,
)

pytestmark = pytest.mark.integration
PASSWORD = "isolated-xray-status-test-password"
KEY = "isolated-xray-node-key"
DIGEST = "ab" * 32


class StatusServer(instances_pb2_grpc.XrayInstancesServiceServicer):
    def __init__(self) -> None:
        self.calls: list[str] = []
        self.state = instances_pb2.XRAY_INSTANCE_STATE_READY
        self.failure: grpc.StatusCode | None = None

    async def GetStatus(
        self,
        request: instances_pb2.XrayInstanceRequest,
        context: aio.ServicerContext,
    ) -> instances_pb2.XrayInstanceStatus:
        self.calls.append(request.id)
        metadata = tuple(context.invocation_metadata() or ())
        if ("x-api-key", KEY) not in metadata:
            await context.abort(grpc.StatusCode.UNAUTHENTICATED)
        if self.failure is not None:
            await context.abort(self.failure, "private upstream detail")
        if request.id != "primary":
            await context.abort(grpc.StatusCode.NOT_FOUND)
        assert [field.name for field, _ in request.ListFields()] == ["id"]
        status = instances_pb2.XrayInstanceStatus(
            id=request.id, state=self.state, node_version="0.0.0-test"
        )
        if self.state == instances_pb2.XRAY_INSTANCE_STATE_READY:
            status.xray_version = "26.1.1"
            status.applied_config_sha256 = DIGEST
            status.keep_alive_expires_at.FromDatetime(
                datetime(2026, 1, 1, tzinfo=UTC)
            )
        return status


@pytest.fixture
async def headers(app: FastAPI, client: AsyncClient) -> dict[str, str]:
    container = cast(AsyncContainer, app.state.dishka_container)
    async with container() as scope:
        roles = await scope.get(IRoleService)
        role = await roles.create(RoleCreate(key="xray-status", title="Xray"))
        users = await scope.get(IUserCreateService)
        admin = await users.create(
            UserCreate(
                first_name="Xray",
                last_name="Admin",
                mobile="09120000179",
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


async def test_status(
    client: AsyncClient,
    headers: dict[str, str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    read = XrayGateway.status

    async def read_after_sql(
        self: XrayGateway, node: NodeModel, instance_id: str
    ) -> StatusResult:
        unit = PGUnitOfWork.current()
        assert unit is None or not unit.in_transaction
        result = await read(self, node, instance_id)
        return result

    monkeypatch.setattr(XrayGateway, "status", read_after_sql)
    suffix = "/xray/instances/primary/status"
    absent = f"/admin/nodes/9999999{suffix}"
    assert (await client.get(absent)).status_code == 401
    missing = await client.get(absent, headers=headers)
    assert missing.status_code == 404, missing.text

    ca = trustme.CA()
    cert = ca.issue_cert("127.0.0.1")
    key_pair = (cert.private_key_pem.bytes(), cert.cert_chain_pems[0].bytes())
    server = aio.server()
    remote = StatusServer()
    instances_pb2_grpc.add_XrayInstancesServiceServicer_to_server(
        remote, server
    )
    port = server.add_secure_port(
        "127.0.0.1:0", grpc.ssl_server_credentials([key_pair])
    )
    await server.start()
    try:
        created = await client.post(
            "/admin/nodes",
            headers=headers,
            json={
                "name": "Xray test",
                "address": "127.0.0.1",
                "port": port,
                "ca_pem": ca.cert_pem.bytes().decode(),
            },
        )
        assert created.status_code == 201, created.text
        node_id = created.json()["data"]["id"]
        path = f"/admin/nodes/{node_id}"
        url = f"{path}{suffix}"
        no_key = await client.get(url, headers=headers)
        assert no_key.status_code == 400, no_key.text
        assert no_key.json()["error"]["message_code"] == "node_key_unavailable"

        updated = await client.patch(
            path, headers=headers, json={"api_key": KEY}
        )
        assert updated.status_code == 200, updated.text
        invalid = await client.get(
            f"{path}/xray/instances/INVALID/status", headers=headers
        )
        assert invalid.status_code == 422, invalid.text
        assert not remote.calls

        ready = await client.get(url, headers=headers)
        assert ready.status_code == 200, ready.text
        assert ready.headers["Cache-Control"] == "no-store"
        body = ready.json()
        assert "status_code" not in body
        data = body["data"]
        assert data["node_id"] == node_id
        assert data["instance_id"] == "primary"
        assert data["state"] == "ready"
        assert data["node_version"] == "0.0.0-test"
        assert data["xray_version"] == "26.1.1"
        assert data["keep_alive_expires_at"] == "2026-01-01T00:00:00Z"
        assert data["applied_config_sha256"] == DIGEST
        assert datetime.fromisoformat(data["received_at"]).tzinfo is not None

        remote.state = instances_pb2.XRAY_INSTANCE_STATE_FAILED
        failed = await client.get(url, headers=headers)
        assert failed.status_code == 200, failed.text
        data = failed.json()["data"]
        assert data["state"] == "failed"
        assert data["xray_version"] is None
        assert data["applied_config_sha256"] is None
        assert data["keep_alive_expires_at"] is None

        missing_instance = await client.get(
            f"{path}/xray/instances/other/status", headers=headers
        )
        assert missing_instance.status_code == 404, missing_instance.text
        assert missing_instance.headers["Cache-Control"] == "no-store"
        assert missing_instance.json()["error"]["message_code"] == (
            "xray_instance_not_found"
        )
        remote.failure = grpc.StatusCode.DEADLINE_EXCEEDED
        timeout = await client.get(url, headers=headers)
        assert timeout.status_code == 504, timeout.text
        assert "private upstream detail" not in timeout.text

        deleted = await client.delete(path, headers=headers)
        assert deleted.status_code == 200, deleted.text
        disabled = await client.get(url, headers=headers)
        assert disabled.status_code == 400, disabled.text
        assert disabled.json()["error"]["message_code"] == "node_disabled"
        assert remote.calls == ["primary", "primary", "other", "primary"]
    finally:
        await server.stop(grace=None)
