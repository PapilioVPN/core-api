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
            filters: Filter reader for the requested audit collection.

        Returns:
            None.
        """
        self.reader = reader
        self.filters = filters

    async def search(
        self, data: AuditSearch, *, actor_id: int | None = None
    ) -> AuditSearchResult:
        """List matching history and its collection's filter options.

        Args:
            data: Original validated search input.
            actor_id: Historical actor identity or None for the global list.

        Returns:
            Matching page and collection-wide filter counts and time bounds.
        """
        AuditSearchValidator.time_range(data.since, data.until)
        page = await self.reader.search(
            data,
            limit=data.per_page,
            offset=(data.page - 1) * data.per_page,
            actor_id=actor_id,
        )
        options = await self.filters.get_options(actor_id=actor_id)
        return AuditSearchResult(page=page, options=options)
