"""Search predicates and ordering shared by payment hits and their count."""

from papilio.types.constants import INT64_MAX
from papilio.types.enums import SortOrder
from sqlalchemy import ColumnElement, Select, asc, desc, or_, select
from sqlmodel import col

from src.apps.finance.crypto.gateways.infra.pg.tables import CryptoGatewayTable

from ....domain.dtos.search import PaymentSearch
from ....domain.enums.sort import PaymentSort
from ..tables import CryptoPaymentTable


class PaymentSearchSQL:
    @staticmethod
    def text(q: str) -> ColumnElement[bool]:
        """Match literal text and exact payment IDs that fit a BIGINT."""
        table = CryptoPaymentTable
        conditions = [
            col(table.description).icontains(q, autoescape=True),
            col(table.invoice_ref).icontains(q, autoescape=True),
            col(table.payment_ref).icontains(q, autoescape=True),
            col(CryptoGatewayTable.title).icontains(q, autoescape=True),
        ]
        if q.isdecimal() and 0 < (id := int(q)) <= INT64_MAX:
            conditions.append(col(table.id) == id)
        return or_(*conditions)

    @staticmethod
    def select(data: PaymentSearch) -> Select[tuple[CryptoPaymentTable]]:
        """Build the filtered payment selection with stable ordering."""
        table = CryptoPaymentTable
        stmt = select(table)
        if data.q is not None:
            gateway = CryptoGatewayTable
            stmt = stmt.join(
                gateway, col(gateway.id) == col(table.gateway_id)
            ).where(PaymentSearchSQL.text(data.q))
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
        return stmt.order_by(direction(col(table.id)))
