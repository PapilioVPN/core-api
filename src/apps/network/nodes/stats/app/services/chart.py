"""Read the selected node's chart using its stored observations."""

from papilio.utils.dates import utc_now

from src.apps.network.nodes.registry.app.services.crud import NodeService

from ...domain.dtos.chart import ChartQuery
from ...domain.models.chart import Chart
from ..helpers.chart import ChartBuilder
from ..interfaces.repositories import IStatsRepository


class ChartService:
    def __init__(self, repo: IStatsRepository, nodes: NodeService) -> None:
        self.repo = repo
        self.nodes = nodes

    async def read(self, id: int, query: ChartQuery) -> Chart:
        """Read a bounded chart for an existing registered node.

        Args:
            id: Managed node identity.
            query: Selected period and its display resolution.

        Returns:
            The series and its full-range metadata, possibly empty.

        Raises:
            NotFoundException: The registered node is absent.
        """
        await self.nodes.get_by_id(id)
        window = ChartBuilder.window(query.type, utc_now())
        rows = await self.repo.read(id, window)
        chart = ChartBuilder.chart(window, rows)
        return chart
