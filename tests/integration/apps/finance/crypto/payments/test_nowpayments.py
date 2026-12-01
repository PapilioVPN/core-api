"""Reconcile a hosted NOWPayments payment through Finance."""

from asyncio import Event, create_task, wait_for
from decimal import Decimal
from hmac import digest
from json import loads
from typing import cast
from uuid import uuid4

import orjson
import pytest
from dishka import AsyncContainer
from fastapi import FastAPI
from httpx import AsyncClient, Response
from papilio.infra.db.uow import PGUnitOfWork, UnitOfWork
from pydantic import SecretStr
from sqlalchemy import select

from src.apps.core.access.auth.domain.enums.permissions import AdminPermission
from src.apps.core.access.auth.domain.models.identity import AdminIdentity
from src.apps.core.access.auth.routers.dependencies.identity import (
    current_admin,
)
from src.apps.finance.crypto.gateways.app.interfaces.configs import (
    IConfigService,
    IGatewayConfigCodec,
)
from src.apps.finance.crypto.gateways.domain.enums.kind import GatewayKind
from src.apps.finance.crypto.payments.app.interfaces.services import (
    IPaymentService,
)
from src.apps.finance.crypto.payments.domain.enums.status import PaymentStatus
from src.apps.finance.crypto.payments.domain.models.invoice import (
    InvoiceResult,
)
from src.apps.finance.crypto.payments.infra.broker.config import BrokerConfig
from src.apps.finance.crypto.payments.infra.nowpayments.client import (
    NowPaymentsClient,
)
from src.bootstrap.outbox import pending

pytestmark = pytest.mark.integration


@pytest.mark.parametrize("kind", [GatewayKind.NOWPAYMENTS])
@pytest.mark.parametrize("callback_wins", [False, True])
async def test_verify_nowpayments(
    app: FastAPI,
    client: AsyncClient,
    gateway_ids: dict[GatewayKind, int],
    kind: GatewayKind,
    webhook_key: SecretStr,
    monkeypatch: pytest.MonkeyPatch,
    callback_wins: bool,
) -> None:
    grants: dict[str, int] = {"finance": AdminPermission.READ}

    async def admin() -> AdminIdentity:
        return AdminIdentity(1, 1, grants, uuid4(), False)

    app.dependency_overrides[current_admin] = admin
    gateway_id = gateway_ids[kind]
    container = cast(AsyncContainer, app.state.dishka_container)
    quote = Decimal("12.34567890123456789")
    ref = "5745459419"
    invoice = uuid4().hex
    async with container() as scope:
        configs = await scope.get(IConfigService)
        codec = await scope.get(IGatewayConfigCodec)
        config = await configs.find(gateway_id)
        assert config is not None
        api_key = codec.open(config.config)
        assert api_key is not None
        payments = await scope.get(IPaymentService)
        payment = await payments.create(
            gateway_id=gateway_id,
            amount=1_000_000,
            quote_amount=quote,
            quote_currency="USD",
            description="Verify issued invoice",
        )
        issued = await payments.save_invoice(
            payment.id,
            InvoiceResult(
                PaymentStatus.PENDING,
                invoice,
                "https://example.invalid/invoice",
            ),
        )

    path = f"/admin/crypto/payments/{issued.id}/verify"
    data = {"payment_id": ref}
    assert (await client.patch(path, json=data)).status_code == 403
    grants["finance"] |= AdminPermission.UPDATE
    invalid = await client.patch(path, json={"payment_id": "../example"})
    assert invalid.status_code == 422
    notice = {
        "payment_id": ref,
        "invoice_id": invoice,
        "payment_status": "confirming",
        "price_amount": str(quote),
        "price_currency": "usd",
    }
    started, release = Event(), Event()
    status = 200
    delay = False

    async def get(
        self: NowPaymentsClient, path: str, *, headers: dict[str, str]
    ) -> Response:
        assert UnitOfWork.current() is None
        assert path == f"/payment/{ref}"
        assert headers == {"x-api-key": api_key.get_secret_value()}
        if delay:
            started.set()
            await release.wait()
        return Response(status, json=notice)

    monkeypatch.setattr(NowPaymentsClient, "get", get)
    for field, wrong in (
        ("invoice_id", "another"),
        ("payment_id", "5745459420"),
        ("price_amount", "12.35"),
        ("price_currency", "eur"),
    ):
        original = notice[field]
        notice[field] = wrong
        mismatch = await client.patch(path, json=data)
        assert mismatch.status_code == 400, mismatch.text
        notice[field] = original

    status = 429
    unavailable = await client.patch(path, json=data)
    assert unavailable.status_code == 400
    assert unavailable.json()["success"] is False
    assert (
        unavailable.json()["error"]["message_code"]
        == "nowpayments_status_unavailable"
    )
    status = 404
    missing = await client.patch(path, json=data)
    assert missing.status_code == 404
    status = 200
    observed = await client.patch(path, json=data)
    assert observed.status_code == 200, observed.text
    assert observed.json()["data"]["provider_status"] == "confirming"
    assert observed.json()["data"]["payment"]["status"] == "pending"

    notice["payment_status"] = "finished"
    if callback_wins:
        delay = True
        verification = create_task(client.patch(path, json=data))
        try:
            await wait_for(started.wait(), timeout=4)
            signature = digest(
                webhook_key.get_secret_value().encode(),
                orjson.dumps(notice, option=orjson.OPT_SORT_KEYS),
                "sha512",
            ).hex()
            delivered = await client.post(
                f"/hooks/crypto/nowpayments/{gateway_id}",
                json=notice,
                headers={"x-nowpayments-sig": signature},
            )
            assert delivered.status_code == 200, delivered.text
        finally:
            release.set()
            response = await wait_for(verification, timeout=4)
    else:
        response = await client.patch(path, json=data)

    assert response.status_code == 200, response.text
    output = response.json()["data"]
    assert output["provider_status"] == "finished"
    assert output["payment"]["payment_ref"] == ref
    assert output["payment"]["status"] == "confirmed"
    assert output["payment"]["id"] == issued.id
    assert api_key.get_secret_value() not in response.text

    replay = await client.patch(path, json=data)
    assert replay.status_code == 200, replay.text
    async with container() as scope:
        uow = await scope.get(PGUnitOfWork)
        events = await uow.execute(
            select(pending.c.payload).where(
                pending.c.queue == BrokerConfig.confirmed
            )
        )
        payloads = [loads(event)["event"] for event in events.scalars()]
    assert payloads.count({"payment_id": issued.id}) == 1
