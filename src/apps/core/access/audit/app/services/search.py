"""Panel search over committed audit operations."""

from src.apps.core.access.audit.app.interfaces.repositories import IAuditReader
from src.apps.core.access.audit.app.validators.search import (
    AuditSearchValidator,
)
from src.apps.core.access.audit.domain.dtos.search import AuditSearch
from src.apps.core.access.audit.domain.models.search import AuditSearchResult


class AuditSearchService:
    def __init__(self, reader: IAuditReader) -> None:
        """Bind reads to the current PostgreSQL request.

        Args:
            reader: Audit history and option reader.

        Returns:
            None.
        """
        self.reader = reader

    async def search(self, data: AuditSearch) -> AuditSearchResult:
        """List matching history and the options available for the search text.

        Args:
            data: Original validated search input.

        Returns:
            Matching page and options counted before selected filters.
        """
        AuditSearchValidator.time_range(data.since, data.until)
        page = await self.reader.search(
            data,
            limit=data.per_page,
            offset=(data.page - 1) * data.per_page,
        )
        options = await self.reader.get_options(data.q)
        return AuditSearchResult(page=page, options=options)
