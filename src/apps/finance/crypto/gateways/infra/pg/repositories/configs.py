"""Read and replace encrypted configurations by gateway identity."""

from collections.abc import Sequence

from papilio.infra.db.repositories.backends.postgresql import (
    PGTimestampRepository,
)
from pydantic import JsonValue
from sqlalchemy import update
from sqlmodel import col, select

from src.apps.finance.crypto.gateways.domain.enums.kind import GatewayKind
from src.apps.finance.crypto.gateways.domain.models.db import ConfigModel

from ..tables import CryptoConfigTable, CryptoGatewayTable


class ConfigRepository(PGTimestampRepository[ConfigModel]):
    table = CryptoConfigTable

    async def find(self, gateway_id: int) -> ConfigModel | None:
        """Read the configuration for a gateway identity, if saved."""
        config = await self.get_one(col(self.table.gateway_id) == gateway_id)
        return config

    async def find_many(self, gateway_ids: set[int]) -> Sequence[ConfigModel]:
        """Read existing configurations by their gateway primary keys.

        Args:
            gateway_ids: Distinct account IDs in the selected payment group.

        Returns:
            Existing configuration records for those accounts.
        """
        configs = (
            await self.get_all(col(self.table.gateway_id).in_(gateway_ids))
            if gateway_ids
            else ()
        )
        return configs

    async def find_by_kind(self, kind: GatewayKind) -> ConfigModel | None:
        """Read a configuration by the kind of its owning gateway."""
        table = self.table
        gateway = CryptoGatewayTable
        stmt = (
            select(table)
            .join(gateway, col(table.gateway_id) == col(gateway.id))
            .where(col(gateway.kind) == kind)
        )
        result = await self.uow.execute(stmt)
        config = result.scalar_one_or_none()
        return config

    async def find_for_gateway(
        self,
        gateway_id: int,
        kind: GatewayKind,
        *,
        is_active: bool | None = None,
    ) -> ConfigModel | None:
        """Read configuration with the account filters in one selection."""
        table = self.table
        gateway = CryptoGatewayTable
        stmt = (
            select(table)
            .join(gateway, col(table.gateway_id) == col(gateway.id))
            .where(
                col(table.gateway_id) == gateway_id, col(gateway.kind) == kind
            )
        )
        if is_active is not None:
            stmt = stmt.where(col(gateway.is_active) == is_active)
        result = await self.uow.execute(stmt)
        config = result.scalar_one_or_none()
        return config

    async def replace(
        self, gateway_id: int, data: dict[str, JsonValue]
    ) -> ConfigModel | None:
        """Replace the encrypted configuration for the given gateway."""
        table = self.table
        stmt = (
            update(table)
            .where(col(table.gateway_id) == gateway_id)
            .values(config=data)
            .returning(table)
            .execution_options(
                populate_existing=True, synchronize_session=False
            )
        )
        result = await self.uow.execute(stmt)
        config = result.scalar_one_or_none()
        return config
