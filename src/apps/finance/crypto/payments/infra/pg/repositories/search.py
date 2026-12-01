"""Read filtered payment pages and their text-scoped facets."""

from collections import Counter
from datetime import datetime

from papilio.infra.db.repositories.backends.postgresql import PGReader
from papilio.infra.db.tools.read import fetch_page
from papilio.schemas.results import PagedType
from papilio.types.constants import INT64_MAX
from papilio.types.enums import SortOrder
from sqlalchemy import Select, asc, desc, func, or_, select
from sqlmodel import col

from src.apps.finance.crypto.gateways.infra.pg.tables import CryptoGatewayTable

from ....domain.dtos.search import PaymentSearch
from ....domain.enums.sort import PaymentSort
from ....domain.enums.status import PaymentStatus
from ....domain.models.db import PaymentModel
from ....domain.models.search import GatewayOption, PaymentOptions
from ..tables import CryptoPaymentTable


class PaymentSearchReader(PGReader):
    async def search(
        self, data: PaymentSearch, *, limit: int, offset: int
    ) -> PagedType[PaymentModel]:
        """Read one bounded page of matching payments.

        Args:
            data: Validated filters and sort settings.
            limit: Maximum number of payments.
            offset: Number of matching payments to skip.

        Returns:
            Ordered payments and their total before paging.
        """
        table = CryptoPaymentTable
        stmt = self._matching(data.q)
        if data.gateway_id is not None:
            stmt = stmt.where(col(table.gateway_id).in_(data.gateway_id))
        if data.status is not None:
            stmt = stmt.where(col(table.status).in_(data.status))
        if data.min_amount is not None:
            stmt = stmt.where(col(table.amount) >= data.min_amount)
        if data.max_amount is not None:
            stmt = stmt.where(col(table.amount) <= data.max_amount)
        if data.since is not None:
            stmt = stmt.where(col(table.created_at) >= data.since)
        if data.until is not None:
            stmt = stmt.where(col(table.created_at) < data.until)

        direction = asc if data.sort_order is SortOrder.ASC else desc
        if data.sort_by is PaymentSort.AMOUNT:
            stmt = stmt.order_by(direction(col(table.amount)))
        elif data.sort_by is PaymentSort.CREATED_AT:
            stmt = stmt.order_by(direction(col(table.created_at)))
        stmt = stmt.order_by(direction(col(table.id)))
        page = await fetch_page(self.uow, stmt, limit=limit, offset=offset)
        return page

    async def options(self, q: str | None) -> PaymentOptions:
        """Read counts and bounds in one grouped selection.

        Args:
            q: Literal text or internal ID shared with the page selection.

        Returns:
            Gateway and state counts, rial bounds and UTC creation bounds.
        """
        table = CryptoPaymentTable
        gateways = col(table.gateway_id), col(CryptoGatewayTable.title)
        groups = (*gateways, col(table.status))
        amount = col(table.amount)
        created = col(table.created_at)
        stmt = (
            self._matching(q)
            .with_only_columns(
                *groups,
                func.count(),
                func.min(amount),
                func.max(amount),
                func.min(created),
                func.max(created),
                maintain_column_froms=True,
            )
            .group_by(*groups)
        )
        result = await self.uow.execute(stmt)
        gateway_counts: Counter[tuple[int, str]] = Counter()
        status_counts: Counter[PaymentStatus] = Counter()
        amounts: list[int] = []
        times: list[datetime] = []
        for (
            id,
            title,
            status,
            count,
            low,
            high,
            first,
            last,
        ) in result.tuples():
            gateway_counts[id, title] += count
            status_counts[status] += count
            amounts.extend((low, high))
            times.extend(value for value in (first, last) if value is not None)
        options = PaymentOptions(
            gateways=[
                GatewayOption(id, title, count)
                for (id, title), count in sorted(gateway_counts.items())
            ],
            statuses=dict(status_counts),
            min_amount=min(amounts, default=None),
            max_amount=max(amounts, default=None),
            first=min(times, default=None),
            last=max(times, default=None),
        )
        return options

    @staticmethod
    def _matching(q: str | None) -> Select[tuple[CryptoPaymentTable]]:
        table = CryptoPaymentTable
        gateway = CryptoGatewayTable
        stmt = select(table).join(
            gateway, col(gateway.id) == col(table.gateway_id)
        )
        if q is not None:
            conditions = [
                col(table.description).icontains(q, autoescape=True),
                col(table.invoice_ref).icontains(q, autoescape=True),
                col(table.payment_ref).icontains(q, autoescape=True),
                col(gateway.title).icontains(q, autoescape=True),
            ]
            if len(q) <= 19 and q.isdecimal() and (id := int(q)) <= INT64_MAX:
                conditions.append(col(table.id) == id)
            stmt = stmt.where(or_(*conditions))
        return stmt
