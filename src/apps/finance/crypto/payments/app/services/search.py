"""Read current crypto payment pages and filter options."""

from papilio.types.constants import INT64_MAX

from ...domain.dtos.search import PaymentSearch
from ...domain.models.search import PaymentSearchResult
from ..interfaces.search import IPaymentSearchReader
from ..validators.search import PaymentSearchValidator


class PaymentSearchService:
    def __init__(self, reader: IPaymentSearchReader) -> None:
        self.reader = reader

    async def search(self, data: PaymentSearch) -> PaymentSearchResult:
        """Read a filtered page and options for all its text matches.

        Args:
            data: Validated search text, filters, sorting and pagination.

        Returns:
            Ordered payments with totals and filter options before selections.

        Raises:
            ValidationException: The selected amount or time bounds conflict.
        """
        PaymentSearchValidator.ranges(data)
        page = await self.reader.search(
            data,
            limit=data.per_page,
            offset=min((data.page - 1) * data.per_page, INT64_MAX),
        )
        options = await self.reader.options(data.q)
        return PaymentSearchResult(page, options)
