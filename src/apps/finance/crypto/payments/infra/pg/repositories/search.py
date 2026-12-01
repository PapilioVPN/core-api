"""Read a payment page and its total from PostgreSQL."""

from papilio.infra.db.repositories.backends.postgresql import PGReader
from papilio.infra.db.tools.read import fetch_page
from papilio.schemas.results import PagedType

from ....domain.dtos.search import PaymentSearch
from ....domain.models.db import PaymentModel
from ..sql.search import PaymentSearchSQL


class PaymentSearchReader(PGReader):
    async def search(
        self, data: PaymentSearch, *, limit: int, offset: int
    ) -> PagedType[PaymentModel]:
        """Read a bounded page and the total matching the query.

        Args:
            data: Validated search text, filters and sorting.
            limit: Maximum number of payments to return.
            offset: Number of ordered matches to skip.

        Returns:
            Payment rows and their total before pagination.
        """
        stmt = PaymentSearchSQL.select(data)
        page = await fetch_page(self.uow, stmt, limit=limit, offset=offset)
        return page
