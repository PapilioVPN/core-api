"""Panel search over committed audit operations."""

from src.apps.core.access.audit.app.interfaces.repositories import (
    IAuditFilterReader,
    IAuditReader,
)
from src.apps.core.access.audit.app.validators.search import (
    AuditSearchValidator,
)
from src.apps.core.access.audit.domain.dtos.search import AuditSearch
from src.apps.core.access.audit.domain.models.search import AuditSearchResult


class AuditSearchService:
    def __init__(
        self, reader: IAuditReader, filters: IAuditFilterReader
    ) -> None:
        """Bind reads to the current PostgreSQL request.

        Args:
            reader: Audit history reader.
            filters: Collection-wide filter reader.

        Returns:
            None.
        """
        self.reader = reader
        self.filters = filters

    async def search(self, data: AuditSearch) -> AuditSearchResult:
        """List matching history and options for the full audit collection.

        Args:
            data: Original validated search input.

        Returns:
            Matching page and collection-wide filter counts and time bounds.
        """
        AuditSearchValidator.time_range(data.since, data.until)
        page = await self.reader.search(
            data,
            limit=data.per_page,
            offset=(data.page - 1) * data.per_page,
        )
        options = await self.filters.get_options()
        return AuditSearchResult(page=page, options=options)
