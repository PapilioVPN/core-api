"""Apply coordinated display priority changes as one transaction."""

from papilio.infra.db.tools.decorators import transactional
from papilio.tools.checks import IDChecks

from ...domain.dtos.order import NodeOrder
from ...domain.models.db import NodeModel
from ..interfaces.repositories import INodeRepository
from ..validators.order import OrderValidator


class NodeOrderService(IDChecks[NodeModel]):
    entity = "Node"

    def __init__(self, repo: INodeRepository) -> None:
        self.repo = repo

    @transactional
    async def update(self, data: NodeOrder) -> tuple[NodeModel, ...]:
        """Change the selected nodes' display priorities together.

        Args:
            data: Node IDs and their explicit or automatic priorities.

        Returns:
            The updated nodes in request order.

        Raises:
            ValidationException: The selection repeats a node.
            NotFoundException: A node is absent and the whole write rolls back.
        """
        positions = OrderValidator.positions(data.items)
        stored = await self.repo.set_order(positions)
        by_id = {node.id: node for node in stored}
        return tuple(
            self._check_for_id_existence(id, by_id.get(id)) for id in positions
        )
