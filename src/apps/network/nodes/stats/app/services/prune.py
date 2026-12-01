"""Remove expired host samples in one bounded transaction."""

from papilio.infra.db.tools.decorators import transactional
from papilio.utils.dates import utc_now

from ...domain.enums.period import Period
from ..helpers.chart import ChartBuilder
from ..interfaces.repositories import IStatsRepository

PRUNE_LIMIT = 5000


class PruneService:
    def __init__(self, repo: IStatsRepository) -> None:
        self.repo = repo

    @transactional
    async def prune(self) -> tuple[int, ...]:
        """Return IDs deleted before the longest chart's aligned boundary."""
        cutoff = ChartBuilder.window(Period.WEEK, utc_now()).start
        removed = await self.repo.prune(cutoff, PRUNE_LIMIT)
        return removed
