"""Read independent options for the Finance payment collection."""

from papilio.infra.db.repositories.backends.postgresql import PGReader
from sqlalchemy import func, select
from sqlmodel import col

from src.apps.finance.crypto.gateways.infra.pg.tables import CryptoGatewayTable

from ....domain.enums.status import PaymentStatus
from ....domain.models.search import GatewayOption, PaymentBounds
from ..tables import CryptoPaymentTable


class PaymentFilterReader(PGReader):
    async def get_gateways(self) -> list[GatewayOption]:
        """Return gateway payment counts ordered by title and ID."""
        payment, gateway = CryptoPaymentTable, CryptoGatewayTable
        id, title = col(gateway.id), col(gateway.title)
        stmt = (
            select(id, title, func.count())
            .select_from(payment)
            .join(gateway, id == col(payment.gateway_id))
            .group_by(id, title)
            .order_by(title, id)
        )
        result = await self.uow.execute(stmt)
        options = [GatewayOption(*row) for row in result.tuples()]
        return options

    async def get_statuses(self) -> dict[PaymentStatus, int]:
        """Return payment counts by stored status."""
        status = col(CryptoPaymentTable.status)
        stmt = select(status, func.count()).group_by(status)
        result = await self.uow.execute(stmt)
        counts = dict(result.tuples().all())
        return counts

    async def get_bounds(self) -> PaymentBounds:
        """Return rial and UTC creation bounds, or nulls when empty."""
        table = CryptoPaymentTable
        amount, created = col(table.amount), col(table.created_at)
        stmt = select(
            func.min(amount),
            func.max(amount),
            func.min(created),
            func.max(created),
        )
        result = await self.uow.execute(stmt)
        bounds = PaymentBounds(*result.tuples().one())
        return bounds
