"""Read current crypto payment pages and filter options."""

from papilio.schemas.results import PagedType
from papilio.types.constants import INT64_MAX

from ...domain.dtos.search import PaymentSearch
from ...domain.models.db import PaymentModel
from ...domain.models.search import PaymentOptions
from ..interfaces.repositories import (
    IPaymentFilterReader,
    IPaymentSearchReader,
)
from ..validators.search import PaymentSearchValidator


class PaymentSearchService:
    def __init__(
        self, reader: IPaymentSearchReader, filters: IPaymentFilterReader
    ) -> None:
        self.reader = reader
        self.filters = filters

    async def search(self, data: PaymentSearch) -> PagedType[PaymentModel]:
        """Read a filtered payment page.

        Args:
            data: Validated search text, filters, sorting and pagination.

        Returns:
            Ordered payments and the total matching the query.

        Raises:
            ValidationException: The selected amount or time bounds conflict.
        """
        PaymentSearchValidator.ranges(data)
        page = await self.reader.search(
            data,
            limit=data.per_page,
            offset=min((data.page - 1) * data.per_page, INT64_MAX),
        )
        return page

    async def get_options(self) -> PaymentOptions:
        """Read counts and bounds for the Finance payment collection."""
        gateways = await self.filters.get_gateways()
        statuses = await self.filters.get_statuses()
        bounds = await self.filters.get_bounds()
        return PaymentOptions(gateways, statuses, bounds)
