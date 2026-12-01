"""Exercise gateway metadata and protected settings through the panel."""

from typing import cast
from uuid import uuid4

import pytest
from dishka import AsyncContainer
from fastapi import FastAPI
from httpx import AsyncClient
from papilio.infra.db.uow import PGUnitOfWork
from papilio.infra.redis.client import RedisClient, resolve
from papilio.security.crypto import decrypt
from sqlalchemy import text

from src.apps.core.access.auth.domain.enums.permissions import AdminPermission
from src.apps.core.access.auth.domain.models.identity import AdminIdentity
from src.apps.core.access.auth.routers.dependencies.identity import (
    current_admin,
)
from src.settings.config import CoreSettings

pytestmark = pytest.mark.integration
GATEWAYS = "/admin/crypto/gateways"


async def test_manage_crypto_gateways(
    app: FastAPI, client: AsyncClient, pg: CoreSettings
) -> None:
    grants: dict[str, int] = {"finance": AdminPermission.READ}

    async def admin() -> AdminIdentity:
        return AdminIdentity(1, 1, grants, uuid4(), False)

    app.dependency_overrides[current_admin] = admin
    secret = "fixture-crypto-api-key"
    ipn = "fixture-crypto-ipn-secret"
    data = {
        "kind": "nowpayments",
        "title": "Fixture primary %",
        "icon_url": "https://example.invalid/crypto.png",
        "min_amount": 10_000,
        "max_amount": 100_000,
        "config": {
            "api_key": secret,
            "ipn_secret": ipn,
            "unknown_option": "ignored",
        },
    }
    assert (await client.post(GATEWAYS, json=data)).status_code == 403
    grants["finance"] |= AdminPermission.CREATE
    invalid = await client.post(GATEWAYS, json=data | {"kind": "plisio"})
    assert invalid.status_code == 400, invalid.text
    assert secret not in invalid.text and ipn not in invalid.text
    invalid = await client.post(GATEWAYS, json=data | {"max_amount": 9_999})
    assert invalid.status_code == 400, invalid.text
    created = await client.post(GATEWAYS, json=data)
    assert created.status_code == 201, created.text
    assert secret not in created.text and ipn not in created.text
    id = created.json()["data"]["id"]
    assert (await client.post(GATEWAYS, json=data)).status_code == 409

    assert (
        await client.post(
            GATEWAYS,
            json=data
            | {
                "kind": "plisio",
                "title": "Fixture secondary",
                "config": {"api_key": "plisio-test-key"},
            },
        )
    ).status_code == 201
    page = await client.get(
        GATEWAYS, params={"q": "primary %", "kind": "nowpayments"}
    )
    assert page.status_code == 200, page.text
    assert [row["id"] for row in page.json()["data"]] == [id]
    meta = page.json()["meta"]
    assert meta["pager"]["total_items"] == 1
    facets = {item["key"]: item for item in meta["filters"]}
    assert facets["kind"]["type"] == "checkbox"
    assert facets["kind"]["options"] == [
        {"id": "nowpayments", "label": "NOWPayments", "count": 1}
    ]
    expanded = await client.get(
        GATEWAYS, params=[("kind", "nowpayments"), ("kind", "plisio")]
    )
    assert expanded.status_code == 200, expanded.text
    assert expanded.json()["meta"]["pager"]["total_items"] == 2

    config_path = f"{GATEWAYS}/nowpayments/config"
    config = await client.get(config_path)
    assert config.status_code == 200, config.text
    assert config.json()["data"] == {"key": "nowpayments", "configured": True}
    container = cast(AsyncContainer, app.state.dishka_container)
    redis = await container.get(RedisClient | None)
    key = "finance:crypto:configs:v1:nowpayments"
    if redis is not None:
        raw = await resolve(redis.client.get(key))
        assert raw is not None and secret not in raw and ipn not in raw

    grants["finance"] |= AdminPermission.UPDATE
    path = f"{GATEWAYS}/{id}"
    invalid = await client.patch(path, json={"min_amount": 100_001})
    assert invalid.status_code == 400, invalid.text
    item = await client.get(path)
    assert item.json()["data"]["min_amount"] == 10_000
    updated = await client.patch(
        path, json={"max_amount": None, "is_active": True}
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["data"]["max_amount"] is None

    replacement = {"api_key": "fixture-new-crypto-key", "ipn_secret": ipn}
    rotated = await client.put(f"{path}/config", json=replacement)
    assert rotated.status_code == 200, rotated.text
    assert replacement["api_key"] not in rotated.text
    if redis is not None:
        assert await resolve(redis.client.get(key)) is None

    assert pg.crypto is not None
    async with container() as scope:
        uow = await scope.get(PGUnitOfWork)
        records = await uow.execute(
            text("SELECT config FROM tbl_crypto_configs WHERE key = :key"),
            {"key": "nowpayments"},
        )
        stored = records.scalar_one()
    assert (
        decrypt(stored["api_key"], pg.crypto.encryption_key)
        == replacement["api_key"]
    )
    assert decrypt(stored["ipn_secret"], pg.crypto.encryption_key) == ipn
    assert "unknown_option" not in stored
