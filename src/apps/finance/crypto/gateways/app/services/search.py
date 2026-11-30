"""Compose the panel's gateway page and filter options."""

from src.apps.finance.crypto.gateways.domain.dtos.crud import GatewayList
from src.apps.finance.crypto.gateways.domain.models.search import (
    GatewaySearchResult,
)

from ..interfaces.repositories import IGatewayFilterReader
from ..interfaces.services import IGatewayService


class GatewaySearchService:
    def __init__(
        self, gateways: IGatewayService, filters: IGatewayFilterReader
    ) -> None:
        self.gateways = gateways
        self.filters = filters

    async def search(self, data: GatewayList) -> GatewaySearchResult:
        """Return the filtered page and options over the same title search.

        Args:
            data: Validated title, filters and pagination.

        Returns:
            The gateway page and filter counts before selections.
        """
        page = await self.gateways.list(data)
        options = await self.filters.get_options(data.q)
        return GatewaySearchResult(page=page, options=options)
