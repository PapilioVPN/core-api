"""Verify stored crypto payment terms through the native application scope."""

from collections.abc import AsyncIterator
from decimal import Decimal
from typing import cast
from uuid import uuid4

import pytest
from dishka import AsyncContainer
from fastapi import FastAPI
from httpx import AsyncClient
from papilio.errors.exceptions import NotFoundException
from papilio.infra.db.transaction import transaction
from papilio.infra.db.uow import PGUnitOfWork
from sqlalchemy import delete
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import IntegrityError
from sqlmodel import col, select

from src.apps.finance.crypto.gateways.domain.enums.kind import GatewayKind
from src.apps.finance.crypto.gateways.infra.pg.tables import CryptoGatewayTable
from src.apps.finance.crypto.payments.app.interfaces.repositories import (
    IPaymentRepository,
)
from src.apps.finance.crypto.payments.app.interfaces.services import (
    IPaymentService,
)
from src.apps.finance.crypto.payments.domain.enums.status import PaymentStatus
from src.apps.finance.crypto.payments.domain.models.db import PaymentModel
from src.apps.finance.crypto.payments.infra.pg.tables import CryptoPaymentTable

pytestmark = pytest.mark.integration


@pytest.fixture
async def gateway_ids(
    app: FastAPI, client: AsyncClient
) -> AsyncIterator[dict[GatewayKind, int]]:
    container = cast(AsyncContainer, app.state.dishka_container)
    gateways = CryptoGatewayTable
    payments = CryptoPaymentTable
    async with container() as scope:
        uow = await scope.get(PGUnitOfWork)
        async with transaction():
            stmt = (
                insert(gateways)
                .values(
                    [
                        {
                            "kind": kind,
                            "title": f"Test {kind.value}",
                            "is_active": True,
                        }
                        for kind in GatewayKind
                    ]
                )
                .on_conflict_do_nothing(index_elements=["kind"])
                .returning(col(gateways.id))
            )
            inserted = await uow.execute(stmt)
            created = list(inserted.scalars().all())
            rows = await uow.execute(select(gateways))
            ids = {row.kind: row.id for row in rows.scalars()}
    try:
        yield ids
    finally:
        if created:
            async with container() as scope:
                uow = await scope.get(PGUnitOfWork)
                async with transaction():
                    await uow.execute(
                        delete(payments).where(
                            col(payments.gateway_id).in_(created)
                        )
                    )
                    await uow.execute(
                        delete(gateways).where(col(gateways.id).in_(created))
                    )


async def test_create_and_read_payment(
    app: FastAPI, gateway_ids: dict[GatewayKind, int]
) -> None:
    container = cast(AsyncContainer, app.state.dishka_container)
    gateway_id = gateway_ids[GatewayKind.NOWPAYMENTS]
    quote = Decimal("12345.678901234567890123")

    async with container() as scope:
        payments = await scope.get(IPaymentService)
        created = await payments.create(
            gateway_id=gateway_id,
            amount=3_000_000_010,
            quote_amount=quote,
            quote_currency="USDT",
            description="Fixture payment",
        )
        await payments.create(
            gateway_id=gateway_id,
            amount=10_000,
            quote_amount=Decimal("0.001"),
            quote_currency="USDT",
            description="Second payment without an invoice",
        )
        payment_id = created.id

    async with container() as scope:
        payments = await scope.get(IPaymentService)
        stored = await payments.get_by_id(payment_id)
        assert stored.gateway_id == gateway_id
        assert stored.amount == 3_000_000_010
        assert stored.quote_amount == quote
        assert stored.quote_currency == "USDT"
        assert stored.description == "Fixture payment"
        assert stored.status is PaymentStatus.ISSUING
        assert stored.invoice_ref is None
        assert stored.payment_ref is None
        assert stored.pay_url is None
        assert stored.confirmed_at is None
        assert await payments.find_by_invoice(gateway_id, "missing") is None
        with pytest.raises(NotFoundException):
            await payments.get_by_id(0)


async def test_invoice_reference_is_scoped_to_its_gateway(
    app: FastAPI, gateway_ids: dict[GatewayKind, int]
) -> None:
    container = cast(AsyncContainer, app.state.dishka_container)
    first_id = gateway_ids[GatewayKind.NOWPAYMENTS]
    second_id = gateway_ids[GatewayKind.PLISIO]
    invoice_ref = uuid4().hex
    async with container() as scope:
        repo = await scope.get(IPaymentRepository)
        async with transaction():
            first = await repo.create(
                PaymentModel(
                    gateway_id=first_id,
                    amount=10_000,
                    quote_amount=Decimal("1"),
                    quote_currency="USDT",
                    description="First invoice",
                    invoice_ref=invoice_ref,
                    payment_ref="fixture-payment",
                )
            )
            second = await repo.create(
                PaymentModel(
                    gateway_id=second_id,
                    amount=10_000,
                    quote_amount=Decimal("1"),
                    quote_currency="USDT",
                    description="Second invoice",
                    invoice_ref=invoice_ref,
                )
            )
        first_payment_id, second_payment_id = first.id, second.id
        with pytest.raises(IntegrityError):
            async with transaction():
                await repo.create(
                    PaymentModel(
                        gateway_id=first_id,
                        amount=20_000,
                        quote_amount=Decimal("2"),
                        quote_currency="USDT",
                        description="Duplicate invoice",
                        invoice_ref=invoice_ref,
                    )
                )

    async with container() as scope:
        payments = await scope.get(IPaymentService)
        first = await payments.find_by_invoice(first_id, invoice_ref)
        second = await payments.find_by_invoice(second_id, invoice_ref)
        assert first is not None and first.id == first_payment_id
        assert first.payment_ref == "fixture-payment"
        assert second is not None and second.id == second_payment_id
        assert second.payment_ref is None
