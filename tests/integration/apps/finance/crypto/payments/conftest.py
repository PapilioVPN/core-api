"""Shared receiving accounts for the native crypto payment tests."""

from collections.abc import AsyncIterator
from typing import cast

import pytest
from dishka import AsyncContainer
from fastapi import FastAPI
from httpx import AsyncClient
from papilio.infra.db.transaction import transaction
from papilio.infra.db.uow import PGUnitOfWork
from pydantic import SecretStr
from sqlalchemy import delete
from sqlalchemy.dialects.postgresql import insert
from sqlmodel import col, select

from src.apps.finance.crypto.gateways.app.interfaces.configs import (
    IConfigService,
    IGatewayConfigCodec,
)
from src.apps.finance.crypto.gateways.domain.dtos.crud import GatewayConfig
from src.apps.finance.crypto.gateways.domain.enums.kind import GatewayKind
from src.apps.finance.crypto.gateways.domain.models.db import ConfigModel
from src.apps.finance.crypto.gateways.infra.pg.tables import (
    CryptoConfigTable,
    CryptoGatewayTable,
)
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


@pytest.fixture
async def webhook_key(
    app: FastAPI, gateway_ids: dict[GatewayKind, int], kind: GatewayKind
) -> AsyncIterator[SecretStr]:
    """Reuse the test account's credentials or create them for this test."""
    container = cast(AsyncContainer, app.state.dishka_container)
    gateway_id = gateway_ids[kind]
    async with container() as scope:
        configs = await scope.get(IConfigService)
        codec = await scope.get(IGatewayConfigCodec)
        current = await configs.find(gateway_id)
        created = current is None
        if created:
            data = {"api_key": "fixture-provider-api-key"}
            if kind is GatewayKind.NOWPAYMENTS:
                data["ipn_secret"] = "fixture-nowpayments-ipn"
            settings = GatewayConfig.model_validate(data)
            config = codec.seal(settings)
            assert config is not None
            async with transaction():
                current = await configs.create(
                    ConfigModel(gateway_id=gateway_id, config=config)
                )
        assert current is not None
        secret = (
            codec.open_webhook(current.config)
            if kind is GatewayKind.NOWPAYMENTS
            else codec.open(current.config)
        )
        assert secret is not None
    try:
        yield secret
    finally:
        if created:
            async with container() as scope:
                uow = await scope.get(PGUnitOfWork)
                async with transaction():
                    await uow.execute(
                        delete(CryptoConfigTable).where(
                            col(CryptoConfigTable.gateway_id) == gateway_id
                        )
                    )
