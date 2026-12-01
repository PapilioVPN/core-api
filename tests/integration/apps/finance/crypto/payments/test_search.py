"""Read crypto payment pages through the Finance panel."""

from decimal import Decimal
from typing import cast
from uuid import uuid4

import pytest
from dishka import AsyncContainer
from fastapi import FastAPI
from httpx import AsyncClient, QueryParams

from src.apps.core.access.auth.domain.enums.permissions import AdminPermission
from src.apps.core.access.auth.domain.models.identity import AdminIdentity
from src.apps.core.access.auth.routers.dependencies.identity import (
    current_admin,
)
from src.apps.finance.crypto.gateways.domain.enums.kind import GatewayKind
from src.apps.finance.crypto.payments.app.interfaces.confirm import (
    IConfirmPaymentService,
)
from src.apps.finance.crypto.payments.app.interfaces.services import (
    IPaymentService,
)
from src.apps.finance.crypto.payments.domain.dtos.confirm import (
    InvoiceConfirmation,
)
from src.apps.finance.crypto.payments.domain.enums.status import PaymentStatus
from src.apps.finance.crypto.payments.domain.models.invoice import (
    InvoiceResult,
)

pytestmark = pytest.mark.integration


async def test_payment_search(
    app: FastAPI, client: AsyncClient, gateway_ids: dict[GatewayKind, int]
) -> None:
    grants: dict[str, int] = {"finance": AdminPermission.UPDATE}

    async def admin() -> AdminIdentity:
        return AdminIdentity(1, 1, grants, uuid4(), False)

    app.dependency_overrides[current_admin] = admin
    path = "/admin/crypto/payments"
    assert (await client.get(path)).status_code == 403
    grants["finance"] = AdminPermission.READ
    before = await client.get(path)
    assert before.status_code == 200
    before_filters = {
        item["key"]: item for item in before.json()["meta"]["filters"]
    }
    container = cast(AsyncContainer, app.state.dishka_container)
    now = gateway_ids[GatewayKind.NOWPAYMENTS]
    plisio = gateway_ids[GatewayKind.PLISIO]
    invoice, provider_ref = uuid4().hex, uuid4().hex
    async with container() as scope:
        payments = await scope.get(IPaymentService)
        first = await payments.create(
            gateway_id=now,
            amount=110_000,
            quote_amount=Decimal("1.234567890123456789"),
            quote_currency="USD",
            description="Finance 10% testing",
        )
        other = await payments.create(
            gateway_id=plisio,
            amount=120_000,
            quote_amount=Decimal("12"),
            quote_currency="USD",
            description="Finance 10% second invoice",
        )
        unrelated = await payments.create(
            gateway_id=now,
            amount=90_000,
            quote_amount=Decimal("9"),
            quote_currency="USD",
            description="Finance 100 unrelated",
        )
        await payments.save_invoice(
            other.id, InvoiceResult(PaymentStatus.PENDING, invoice)
        )
        confirm = await scope.get(IConfirmPaymentService)
        await confirm.confirm(
            InvoiceConfirmation(
                plisio, invoice, provider_ref, Decimal("12"), "USD"
            )
        )

    assert first.created_at is not None and other.created_at is not None
    assert unrelated.created_at is not None
    unfiltered = await client.get(path)
    assert unfiltered.status_code == 200
    base_filters = unfiltered.json()["meta"]["filters"]
    params = QueryParams(
        [
            ("q", "finance 10%"),
            ("gateway_id", str(now)),
            ("gateway_id", str(plisio)),
            ("status", "confirmed"),
            ("status", "issuing"),
            ("sort_by", "amount"),
            ("sort_order", "asc"),
            ("per_page", "1"),
        ]
    )
    reply = await client.get(path, params=params)
    assert reply.status_code == 200, reply.text
    result = reply.json()
    assert [item["id"] for item in result["data"]] == [first.id]
    assert result["meta"]["pager"] == {
        "total_items": 2,
        "total_pages": 2,
        "has_prev": False,
        "has_next": True,
    }
    assert {item["value"] for item in result["meta"]["sorts"]["options"]} == {
        "id",
        "amount",
        "created_at",
    }
    second_page = await client.get(path, params=params.set("page", "2"))
    assert [item["id"] for item in second_page.json()["data"]] == [other.id]

    filtered = await client.get(
        path,
        params={"q": "finance 10%", "gateway_id": now, "min_amount": 120_000},
    )
    data = filtered.json()
    assert data["data"] == []
    assert data["meta"]["pager"]["total_items"] == 0
    assert data["meta"]["filters"] == base_filters
    facets = {item["key"]: item for item in base_filters}
    assert (
        facets["gateway_id"]["type"] == facets["status"]["type"] == "checkbox"
    )
    gateway_counts = {
        item["id"]: item["count"] for item in facets["gateway_id"]["options"]
    }
    before_gateways = {
        item["id"]: item["count"]
        for item in before_filters["gateway_id"]["options"]
    }
    assert gateway_counts[now] == before_gateways.get(now, 0) + 2
    assert gateway_counts[plisio] == before_gateways.get(plisio, 0) + 1
    status_counts = {
        item["id"]: item["count"] for item in facets["status"]["options"]
    }
    before_statuses = {
        item["id"]: item["count"]
        for item in before_filters["status"]["options"]
    }
    assert status_counts["issuing"] == before_statuses.get("issuing", 0) + 2
    assert (
        status_counts["confirmed"] == before_statuses.get("confirmed", 0) + 1
    )
    assert facets["amount"]["minimum"] <= 90_000
    assert facets["amount"]["maximum"] >= 120_000
    assert facets["created_at"]["minimum"] <= first.created_at.timestamp()
    assert facets["created_at"]["maximum"] > unrelated.created_at.timestamp()

    for value, expected in ((provider_ref, other.id), (invoice, other.id)):
        match = await client.get(path, params={"q": value})
        assert [item["id"] for item in match.json()["data"]] == [expected]
    upper = other.created_at.isoformat()
    exact = await client.get(
        path,
        params={
            "q": str(first.id),
            "since": first.created_at.isoformat(),
            "until": upper,
        },
    )
    assert [item["id"] for item in exact.json()["data"]] == [first.id]
    empty = await client.get(path, params={"q": uuid4().hex})
    assert empty.json()["data"] == []
    assert empty.json()["meta"]["filters"] == base_filters

    invalid = await client.get(path, params={"since": upper, "until": upper})
    assert invalid.status_code == 400
    invalid = await client.get(
        path, params={"min_amount": 100, "max_amount": 99}
    )
    assert invalid.status_code == 400
