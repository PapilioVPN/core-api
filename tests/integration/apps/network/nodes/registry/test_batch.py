"""Batch node edits through the native authenticated HTTP path."""

from asyncio import gather
from typing import cast

import pytest
from dishka import AsyncContainer
from fastapi import FastAPI
from httpx import AsyncClient

from src.apps.core.access.roles.app.interfaces.services import IRoleService
from src.apps.core.access.roles.domain.dtos.crud import RoleCreate
from src.apps.core.access.users.app.interfaces.writes import IUserCreateService
from src.apps.core.access.users.domain.dtos.crud import UserCreate
from src.apps.network.nodes.health.domain.enums.status import HealthStatus
from src.apps.network.nodes.health.domain.models.check import HealthTarget
from src.apps.network.nodes.health.infra.grpc.health import HealthGateway

pytestmark = pytest.mark.integration
PASSWORD = "isolated-node-batch-test-password"


async def test_update_batch(
    app: FastAPI, client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    url = "/admin/nodes/batch"
    assert (await client.patch(url)).status_code == 401
    container = cast(AsyncContainer, app.state.dishka_container)
    async with container() as scope:
        roles = await scope.get(IRoleService)
        role = await roles.create(RoleCreate(key="node-batch", title="Nodes"))
        users = await scope.get(IUserCreateService)
        admin = await users.create(
            UserCreate(
                first_name="Node",
                last_name="Batch",
                mobile="09120000178",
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
    headers = {
        "Authorization": f"Bearer {login.json()['data']['access_token']}"
    }

    created = await gather(
        *(
            client.post(
                "/admin/nodes",
                headers=headers,
                json={
                    "name": f"Batch {name}",
                    "address": f"batch-{name}.example.net",
                    "port": 8443,
                    "api_key": "test-registry-key",
                },
            )
            for name in ("first", "second", "third")
        )
    )
    assert all(result.status_code == 201 for result in created)
    first, second, third = [result.json()["data"]["id"] for result in created]

    async def check(self: HealthGateway, target: HealthTarget) -> HealthStatus:
        return HealthStatus.REACHABLE

    monkeypatch.setattr(HealthGateway, "check", check)
    health_url = f"/admin/nodes/{first}/health"
    checked = await client.post(health_url, headers=headers)
    assert checked.status_code == 200, checked.text
    assert checked.json()["data"]["status"] == "reachable"

    missing = 9999999
    batch = await client.patch(
        url,
        headers=headers,
        json={
            "items": [
                {"id": first, "changes": {"is_enabled": False}},
                {
                    "id": third,
                    "changes": {"address": "batch-first.example.net"},
                },
                {"id": missing, "changes": {"is_enabled": True}},
                {
                    "id": second,
                    "changes": {"address": "BATCH-NEW.EXAMPLE.NET."},
                },
                {"id": first, "changes": {"is_enabled": True}},
            ]
        },
    )
    assert batch.status_code == 200, batch.text
    body = batch.json()
    disabled, moved = body["data"]
    assert disabled["id"] == first and disabled["is_enabled"] is False
    assert disabled["has_api_key"] is True
    assert (
        moved["id"] == second and moved["address"] == "batch-new.example.net"
    )
    assert moved["has_api_key"] is False
    assert [error["loc"] for error in body["errors"]] == [
        ["items", 1, "changes"],
        ["items", 2, "id"],
        ["items", 4, "id"],
    ]
    assert body["errors"][0]["message_code"] == "conflict"
    assert body["errors"][2]["message_code"] == "duplicate_node"

    health = await client.get(health_url, headers=headers)
    assert health.status_code == 200, health.text
    assert health.json()["data"]["status"] == "unchecked"
    assert health.json()["data"]["last_checked_at"] is None

    unchanged = await client.get(f"/admin/nodes/{third}", headers=headers)
    assert unchanged.json()["data"]["address"] == "batch-third.example.net"
    failed = await client.patch(
        url,
        headers=headers,
        json={
            "items": [
                {"id": first, "changes": {}},
                {"id": missing, "changes": {"name": "Absent"}},
            ]
        },
    )
    assert failed.status_code == 400, failed.text
    assert [error["loc"] for error in failed.json()["error"]["errors"]] == [
        ["items", 0, "changes"],
        ["items", 1, "id"],
    ]
