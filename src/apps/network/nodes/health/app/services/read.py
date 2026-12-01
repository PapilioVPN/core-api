"""Read the latest stored health without contacting the node."""

from papilio.tools.checks import IDChecks

from ...domain.models.check import NodeHealth
from ..interfaces.repositories import IHealthRepository


class HealthService(IDChecks[NodeHealth]):
    entity = "Node"

    def __init__(self, repo: IHealthRepository) -> None:
        self.repo = repo

    async def get(self, id: int) -> NodeHealth:
        """Read the result of the last check or the unchecked state."""
        health = await self.repo.get(id)
        return self._check_for_id_existence(id, health)
