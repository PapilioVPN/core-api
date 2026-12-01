"""Count filter options for all saved crypto gateways."""

from papilio.infra.db.repositories.backends.postgresql import PGReader
from sqlalchemy import func, select
from sqlmodel import col

from src.apps.finance.crypto.gateways.domain.enums.kind import GatewayKind
from src.apps.finance.crypto.gateways.domain.models.search import (
    GatewayOptions,
)

from ..tables import CryptoGatewayTable


class GatewayFilterReader(PGReader):
    async def get_options(self) -> GatewayOptions:
        """Count gateway kinds and activity across all saved gateways.

        Returns:
            Counts per observed kind and activity state.
        """
        table = CryptoGatewayTable
        kind = col(table.kind)
        active = col(table.is_active)
        stmt = select(kind, active, func.count()).group_by(kind, active)
        rows = await self.uow.execute(stmt)
        kinds: dict[GatewayKind, int] = {}
        states: dict[bool, int] = {}
        for provider, enabled, count in rows.tuples():
            kinds[provider] = kinds.get(provider, 0) + count
            states[enabled] = states.get(enabled, 0) + count
        return GatewayOptions(kinds=kinds, states=states)
