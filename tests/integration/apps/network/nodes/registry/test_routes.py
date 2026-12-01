"""Exercise the node registry through the administrator API."""

from typing import cast

import pytest
from dishka import AsyncContainer
from fastapi import FastAPI
from httpx import AsyncClient

from src.apps.core.access.roles.app.interfaces.services import IRoleService
from src.apps.core.access.roles.domain.dtos.crud import RoleCreate
from src.apps.core.access.users.app.interfaces.writes import IUserCreateService
from src.apps.core.access.users.domain.dtos.crud import UserCreate

pytestmark = pytest.mark.integration

PASSWORD = "isolated-node-registry-test-password"


@pytest.fixture
async def headers(app: FastAPI, client: AsyncClient) -> dict[str, str]:
    container = cast(AsyncContainer, app.state.dishka_container)
    async with container() as scope:
        roles = await scope.get(IRoleService)
        role = await roles.create(
            RoleCreate(key="node-operator", title="Nodes")
        )
        users = await scope.get(IUserCreateService)
        admin = await users.create(
            UserCreate(
                first_name="Node",
                last_name="Admin",
                mobile="09120000171",
                role_id=role.id,
                password=PASSWORD,
            ),
            super_admin=True,
        )
        operator = await users.create(
            UserCreate(
                first_name="Node",
                last_name="Operator",
                mobile="09120000172",
                role_id=role.id,
                password=PASSWORD,
            ),
        )

    operator_login = await client.post(
        "/admin/auth/tokens",
        json={"mobile": operator.mobile, "password": PASSWORD},
    )
    assert operator_login.status_code == 200, operator_login.text
    token = operator_login.json()["data"]["access_token"]
    denied = await client.get(
        "/admin/nodes", headers={"Authorization": f"Bearer {token}"}
    )
    assert denied.status_code == 403, denied.text

    login = await client.post(
        "/admin/auth/tokens",
        json={"mobile": admin.mobile, "password": PASSWORD},
    )
    assert login.status_code == 200, login.text
    return {"Authorization": f"Bearer {login.json()['data']['access_token']}"}


async def test_registry(client: AsyncClient, headers: dict[str, str]) -> None:
    url = "/admin/nodes"
    assert (await client.get(url)).status_code == 401
    before = await client.get(url, headers=headers)
    assert before.status_code == 200, before.text
    baseline = before.json()["meta"]
    counts = {
        item["id"]: item["count"] for item in baseline["filters"][0]["options"]
    }
    data = {
        "name": "Node 100%",
        "address": "EDGE.EXAMPLE.NET.",
        "port": 8443,
        "api_key": "test-registry-credential",
    }
    created = await client.post(url, headers=headers, json=data)
    assert created.status_code == 201, created.text
    node = created.json()["data"]
    assert node["address"] == "edge.example.net"
    assert node["default_timeout"] == 10
    assert node["has_api_key"] is True
    assert {"api_key", "api_key_ciphertext", "ca_pem"}.isdisjoint(node)
    path = f"{url}/{node['id']}"
    detail = await client.get(path, headers=headers)
    assert detail.status_code == 200, detail.text
    assert detail.json()["data"] == node

    duplicate = await client.post(url, headers=headers, json=data)
    assert duplicate.status_code == 409, duplicate.text

    second = await client.post(
        url,
        headers=headers,
        json={
            "name": "Node standby",
            "address": "2001:0db8::1",
            "port": 8443,
            "is_enabled": False,
        },
    )
    assert second.status_code == 201, second.text
    assert second.json()["data"]["address"] == "2001:db8::1"
    assert (await client.get(url, headers=headers)).json()["data"][0][
        "id"
    ] == (second.json()["data"]["id"])

    page = await client.get(
        url,
        headers=headers,
        params={"q": "%", "is_enabled": True, "per_page": 1},
    )
    assert page.status_code == 200, page.text
    result = page.json()
    assert result["data"] == [node]
    assert result["meta"]["pager"]["total_items"] == 1
    assert result["meta"]["filters"][0]["key"] == "is_enabled"
    assert {
        item["id"]: item["count"]
        for item in result["meta"]["filters"][0]["options"]
    } == {state: counts.get(state, 0) + 1 for state in (True, False)}
    both = await client.get(
        url, headers=headers, params={"is_enabled": ["true", "false"]}
    )
    assert both.status_code == 200, both.text
    assert both.json()["meta"]["pager"]["total_items"] == (
        baseline["pager"]["total_items"] + 2
    )

    renamed = await client.patch(
        path, headers=headers, json={"name": "Primary"}
    )
    assert renamed.status_code == 200, renamed.text
    assert renamed.json()["data"]["has_api_key"] is True

    moved = await client.patch(path, headers=headers, json={"port": 9443})
    assert moved.status_code == 200, moved.text
    assert moved.json()["data"]["port"] == 9443
    assert moved.json()["data"]["has_api_key"] is False

    invalid = await client.patch(
        path, headers=headers, json={"address": "https://example.net"}
    )
    assert invalid.status_code == 422, invalid.text
    assert (
        await client.patch(path, headers=headers, json={})
    ).status_code == 400
    assert (
        await client.get(f"{url}/9999999", headers=headers)
    ).status_code == 404

    updated = await client.patch(path, headers=headers, json={"sort_order": 0})
    assert updated.status_code == 200, updated.text
    assert updated.json()["data"]["sort_order"] == 0
    node_id = node["id"]
    second_id = second.json()["data"]["id"]
    order = f"{url}/order"
    batch = await client.patch(
        order,
        headers=headers,
        json={
            "items": [
                {"id": node_id, "sort_order": 10},
                {"id": second_id, "sort_order": 0},
            ]
        },
    )
    assert batch.status_code == 200, batch.text
    assert [
        (row["id"], row["sort_order"]) for row in batch.json()["data"]
    ] == [(node_id, 10), (second_id, 0)]

    ordered = await client.get(url, headers=headers, params={"per_page": 100})
    assert ordered.status_code == 200, ordered.text
    assert [
        row["id"]
        for row in ordered.json()["data"]
        if row["id"] in {node_id, second_id}
    ] == [second_id, node_id]

    missing = await client.patch(
        order,
        headers=headers,
        json={
            "items": [
                {"id": node_id, "sort_order": 9},
                {"id": 9999999, "sort_order": 8},
            ]
        },
    )
    assert missing.status_code == 404, missing.text
    detail = await client.get(path, headers=headers)
    assert detail.json()["data"]["sort_order"] == 10

    duplicate = await client.patch(
        order,
        headers=headers,
        json={
            "items": [
                {"id": node_id, "sort_order": 9},
                {"id": node_id, "sort_order": 8},
            ]
        },
    )
    assert duplicate.status_code == 400, duplicate.text
    reset = await client.patch(
        order,
        headers=headers,
        json={"items": [{"id": second_id, "sort_order": None}]},
    )
    assert reset.status_code == 200, reset.text
    assert reset.json()["data"][0]["sort_order"] is None
    automatic = await client.patch(
        path, headers=headers, json={"sort_order": None}
    )
    assert automatic.status_code == 200, automatic.text
    assert automatic.json()["data"]["sort_order"] is None

    assert (await client.delete(path)).status_code == 401
    archived = await client.delete(path, headers=headers)
    assert archived.status_code == 200, archived.text
    inactive = archived.json()["data"]
    assert inactive["id"] == node_id
    assert inactive["is_enabled"] is False
    assert inactive["archived_at"] is not None
    detail = await client.get(path, headers=headers)
    assert detail.json()["data"] == inactive

    rejected = await client.patch(
        path, headers=headers, json={"is_enabled": True}
    )
    assert rejected.status_code == 404, rejected.text
    rejected_order = await client.patch(
        order,
        headers=headers,
        json={
            "items": [
                {"id": second_id, "sort_order": 8},
                {"id": node_id, "sort_order": 9},
            ]
        },
    )
    assert rejected_order.status_code == 404, rejected_order.text

    batch = await client.request(
        "DELETE",
        f"{url}/batch",
        headers=headers,
        json={"ids": [node_id, second_id, 9999999]},
    )
    assert batch.status_code == 200, batch.text
    result = batch.json()
    [retired] = result["data"]
    assert retired["id"] == second_id
    assert retired["sort_order"] is None
    assert retired["archived_at"] is not None
    assert [error["loc"] for error in result["errors"]] == [
        ["ids", 0],
        ["ids", 2],
    ]
    repeated = await client.request(
        "DELETE",
        f"{url}/batch",
        headers=headers,
        json={"ids": [node_id, second_id]},
    )
    assert repeated.status_code == 400, repeated.text
    exceeds_limit = await client.request(
        "DELETE",
        f"{url}/batch",
        headers=headers,
        json={"ids": list(range(1, 102))},
    )
    assert exceeds_limit.status_code == 422, exceeds_limit.text
    assert (await client.delete(path, headers=headers)).status_code == 404
    remaining = await client.get(url, headers=headers)
    assert remaining.status_code == 200, remaining.text
    assert remaining.json()["meta"] == baseline
