"""Select bounded groups of unsettled Plisio invoices."""

from datetime import datetime

from papilio.infra.db.repositories.backends.postgresql import (
    PGPersistenceRepository,
)
from sqlalchemy import select, update
from sqlmodel import col

from src.apps.finance.crypto.gateways.domain.enums.kind import GatewayKind
from src.apps.finance.crypto.gateways.infra.pg.tables import CryptoGatewayTable

from ....domain.enums.status import PaymentStatus
from ....domain.models.db import PaymentModel
from ....domain.models.verify import VerifyTarget
from ..tables import CryptoPaymentTable


class VerifyRepository(PGPersistenceRepository[PaymentModel]):
    table = CryptoPaymentTable

    async def claim(
        self, *, now: datetime, since: datetime, before: datetime, limit: int
    ) -> tuple[int, ...]:
        """Reserve the least recently updated pending Plisio invoice IDs.

        Args:
            now: UTC dispatch time recorded on reserved rows.
            since: Inclusive creation cutoff in UTC.
            before: Exclusive last-update cutoff in UTC.
            limit: Maximum number of claims.

        Returns:
            Reserved payment IDs in selection order.
        """
        table = self.table
        gateway = CryptoGatewayTable
        account = (
            select(col(gateway.id))
            .where(col(gateway.kind) == GatewayKind.PLISIO)
            .scalar_subquery()
        )
        due = (
            select(col(table.id), col(table.updated_at))
            .where(
                col(table.gateway_id) == account,
                col(table.status) == PaymentStatus.PENDING,
                col(table.invoice_ref).is_not(None),
                col(table.created_at) >= since,
                col(table.updated_at) < before,
            )
            .order_by(col(table.updated_at), col(table.id))
            .limit(limit)
            .cte()
        )
        stmt = (
            update(table)
            .where(
                col(table.id) == due.c.id,
                col(table.updated_at) == due.c.updated_at,
                col(table.status) == PaymentStatus.PENDING,
            )
            .values(updated_at=now)
            .returning(col(table.id), due.c.updated_at)
        )
        rows = await self.uow.execute(stmt)
        ordered = sorted(rows.tuples(), key=lambda row: (row[1], row[0]))
        return tuple(id for id, _ in ordered)

    async def selected(self, ids: list[int]) -> tuple[VerifyTarget, ...]:
        """Read the still-pending Plisio invoices in a queued group.

        Args:
            ids: Internal payment identities from the scheduler.

        Returns:
            Materialized invoice terms in the supplied selection order.
        """
        table = self.table
        gateway = CryptoGatewayTable
        stmt = (
            select(
                col(table.id), col(table.gateway_id), col(table.invoice_ref)
            )
            .join(gateway, col(gateway.id) == col(table.gateway_id))
            .where(
                col(table.id).in_(ids),
                col(table.status) == PaymentStatus.PENDING,
                col(table.invoice_ref).is_not(None),
                col(gateway.kind) == GatewayKind.PLISIO,
            )
        )
        rows = await self.uow.execute(stmt)
        targets = {
            id: VerifyTarget(id, gateway_id, ref)
            for id, gateway_id, ref in rows.tuples()
            if ref is not None
        }
        return tuple(targets[id] for id in dict.fromkeys(ids) if id in targets)
