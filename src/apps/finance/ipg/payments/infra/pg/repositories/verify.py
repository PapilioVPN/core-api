"""Claim due IPG payments and persist their bank reference once."""

from datetime import datetime

from papilio.infra.db.repositories.backends.postgresql import (
    PGPersistenceRepository,
)
from sqlalchemy import BigInteger, String, column, select, update, values
from sqlmodel import col

from src.apps.finance.ipg.gateways.domain.enums.kind import GatewayKind
from src.apps.finance.ipg.payments.domain.enums.status import LinkStatus
from src.apps.finance.ipg.payments.domain.models.db import PaymentModel
from src.apps.finance.ipg.payments.domain.models.verify import (
    BankConfirmation,
    CheckTarget,
)

from .....gateways.infra.pg.tables import IPGGatewayTable
from ..tables import IPGPaymentTable


class VerifyRepository(PGPersistenceRepository[PaymentModel]):
    table = IPGPaymentTable

    async def claim(
        self, *, now: datetime, since: datetime, retry_at: datetime, limit: int
    ) -> tuple[int, ...]:
        """Reserve a bounded batch of payment identities.

        Args:
            now: Due cutoff in UTC.
            since: Earliest creation time eligible for automatic verification.
            retry_at: Earliest time any claimed payment can be checked again.
            limit: Maximum number of rows to claim.

        Returns:
            Claimed internal payment IDs.
        """
        table = self.table
        ready = (
            col(table.status) == LinkStatus.READY,
            col(table.next_check_at) <= now,
        )
        due = (
            select(col(table.id))
            .where(
                *ready,
                col(table.created_at) >= since,
                col(table.reference).is_not(None),
                col(table.credential).is_not(None),
            )
            .order_by(col(table.next_check_at), col(table.id))
            .limit(limit)
        )
        stmt = (
            update(table)
            .where(col(table.id).in_(due), *ready)
            .values(next_check_at=retry_at)
            .returning(col(table.id))
        )
        rows = await self.uow.execute(stmt)
        return tuple(sorted(rows.scalars()))

    async def selected(self, ids: list[int]) -> tuple[CheckTarget, ...]:
        """Read the current bank terms for one bounded task."""
        table = self.table
        gateway = IPGGatewayTable
        stmt = (
            select(
                col(table.id),
                col(gateway.kind),
                col(table.amount),
                col(table.reference),
                col(table.credential),
            )
            .join(gateway, col(gateway.id) == col(table.gateway_id))
            .where(
                col(table.id).in_(ids),
                col(table.status) == LinkStatus.READY,
                col(table.reference).is_not(None),
                col(table.credential).is_not(None),
            )
            .order_by(col(table.id))
        )
        rows = await self.uow.execute(stmt)
        targets = tuple(
            CheckTarget(id, kind, amount, reference, credential)
            for id, kind, amount, reference, credential in rows.tuples()
            if reference is not None and credential is not None
        )
        return targets

    async def confirm_many(
        self, confirmations: tuple[BankConfirmation, ...], *, now: datetime
    ) -> tuple[PaymentModel, ...]:
        """Store the verified bank references in one guarded set update."""
        table = self.table
        incoming = values(
            column("id", BigInteger()),
            column("reference", String()),
            column("code", String()),
            name="incoming",
        ).data(
            [(item.id, item.reference, item.code) for item in confirmations]
        )
        stmt = (
            update(table)
            .where(
                col(table.id) == incoming.c.id,
                col(table.reference) == incoming.c.reference,
                col(table.status) == LinkStatus.READY,
            )
            .values(
                status=LinkStatus.CONFIRMED,
                tracking_code=incoming.c.code,
                confirmed_at=now,
                next_check_at=None,
            )
            .returning(table)
        )
        rows = await self.uow.execute(stmt)
        return tuple(rows.scalars())

    async def find(
        self, kind: GatewayKind, reference: str
    ) -> CheckTarget | None:
        """Resolve a callback token to a pending payment on that provider."""
        table = self.table
        gateway = IPGGatewayTable
        stmt = (
            select(
                col(table.id),
                col(gateway.kind),
                col(table.amount),
                col(table.reference),
                col(table.credential),
            )
            .join(gateway, col(gateway.id) == col(table.gateway_id))
            .where(
                col(gateway.kind) == kind,
                col(table.reference) == reference,
                col(table.status) == LinkStatus.READY,
            )
        )
        result = await self.uow.execute(stmt)
        row = result.tuples().one_or_none()
        target = None
        if row is not None:
            id, provider, amount, token, credential = row
            if token is not None and credential is not None:
                target = CheckTarget(id, provider, amount, token, credential)
        return target

    async def confirm(
        self, id: int, *, code: str, now: datetime
    ) -> PaymentModel | None:
        """Record verified evidence only for a payment still awaiting it.

        Args:
            id: Saved payment identity.
            code: Bank reference reported by the provider.
            now: UTC time the Core observed settlement.

        Returns:
            The newly confirmed record, or None on an already resolved attempt.
        """
        table = self.table
        stmt = (
            update(table)
            .where(col(table.id) == id, col(table.status) == LinkStatus.READY)
            .values(
                status=LinkStatus.CONFIRMED,
                tracking_code=code,
                confirmed_at=now,
                next_check_at=None,
            )
            .returning(table)
        )
        result = await self.uow.execute(stmt)
        payment = result.scalar_one_or_none()
        return payment
