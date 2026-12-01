"""Shared receiving accounts for the native crypto payment tests."""

from collections.abc import AsyncIterator
from typing import cast

import pytest
from dishka import AsyncContainer
from fastapi import FastAPI
from httpx import AsyncClient
from papilio.infra.db.transaction import transaction
from papilio.infra.db.uow import PGUnitOfWork
from sqlalchemy import delete
from sqlalchemy.dialects.postgresql import insert
from sqlmodel import col, select

from src.apps.finance.crypto.gateways.domain.enums.kind import GatewayKind
from src.apps.finance.crypto.gateways.infra.pg.tables import CryptoGatewayTable
from src.apps.finance.crypto.payments.infra.pg.tables import CryptoPaymentTable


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
