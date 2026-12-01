"""Read the administrator's node page and its available filters."""

from ...domain.dtos.search import NodeSearch
from ...domain.models.search import NodeSearchResult
from ..interfaces.repositories import INodeRepository


class NodeSearchService:
    def __init__(self, repo: INodeRepository) -> None:
        self.repo = repo

    async def search(self, data: NodeSearch) -> NodeSearchResult:
        """Return matching records and state counts for the registry."""
        page = await self.repo.search(data)
        states = await self.repo.count_states()
        return NodeSearchResult(page=page, states=states)
