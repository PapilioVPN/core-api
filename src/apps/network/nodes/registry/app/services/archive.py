"""Archive nodes and preserve their history."""

from collections.abc import Sequence

from papilio.errors.exceptions import ValidationException
from papilio.infra.db.tools.decorators import transactional
from papilio.schemas.results import BatchResultType
from papilio.tools.checks import IDChecks

from ...domain.models.db import NodeModel
from ..interfaces.repositories import INodeRepository


class NodeArchiveService(IDChecks[NodeModel]):
    entity = "Node"

    def __init__(self, repo: INodeRepository) -> None:
        self.repo = repo

    @transactional
    async def archive(self, id: int) -> NodeModel:
        """Archive one node and return the changed record.

        Args:
            id: Registered node identity.

        Returns:
            The archived node.

        Raises:
            NotFoundException: The node is absent or already archived.
        """
        node = await self.repo.archive_by_id(id)
        return self._check_for_id_existence(id, node)

    @transactional
    async def archive_batch(
        self, ids: Sequence[int]
    ) -> BatchResultType[NodeModel, ValidationException]:
        """Archive the selected nodes and report absent IDs by position.

        Args:
            ids: One to one hundred requested identities.

        Returns:
            Archived nodes in first-requested order and indexed misses.

        Raises:
            ValidationException: No requested node could be archived.
        """
        nodes = await self.repo.archive_by_ids(ids)
        result = self._check_batch_data(ids, nodes, loc=["ids"])
        return result
