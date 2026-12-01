"""Read a page of card payments using the panel's filters."""

from papilio.types.constants import INT64_MAX
from papilio.utils.dates import utc_now

from src.apps.finance.card_to_card.payments.domain.dtos.payments import (
    CardPaymentList,
)
from src.apps.finance.card_to_card.payments.domain.models.search import (
    CardPaymentSearchResult,
)

from ..interfaces.repositories import (
    ICardPaymentFilterReader,
    ICardPaymentRepository,
)
from ..validators.search import CardPaymentSearchValidator


class CardPaymentSearchService:
    def __init__(
        self, repo: ICardPaymentRepository, filters: ICardPaymentFilterReader
    ) -> None:
        self.repo = repo
        self.filters = filters

    async def list(self, data: CardPaymentList) -> CardPaymentSearchResult:
        """Read matching payments with one expiry cutoff for the page.

        Args:
            data: Validated filters and paging values.

        Returns:
            Matching payments in descending ID order and unfiltered options.
        """
        CardPaymentSearchValidator.time_range(data.since, data.until)
        page = await self.repo.list(
            data,
            as_of=utc_now(),
            limit=data.per_page,
            offset=min((data.page - 1) * data.per_page, INT64_MAX),
        )
        options = await self.filters.get_options()
        return CardPaymentSearchResult(page=page, options=options)
