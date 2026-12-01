"""Manage registered node identities and their settings."""

from collections.abc import Sequence

from papilio.errors.exceptions import ValidationException
from papilio.infra.db.tools.conflicts import handle_conflicts
from papilio.infra.db.tools.decorators import transactional
from papilio.tools.checks import IDChecks
from pydantic_core import MISSING

from ...domain.dtos.crud import NodeCreate, NodeUpdate
from ...domain.models.db import NodeModel
from ..interfaces.credentials import INodeKeyCipher
from ..interfaces.repositories import INodeRepository


class NodeService(IDChecks[NodeModel]):
    entity = "Node"

    def __init__(self, repo: INodeRepository) -> None:
        self.repo = repo

    async def get_by_id(self, id: int) -> NodeModel:
        """Read a registered node or report a missing identity."""
        node = await self.repo.get_by_id(id)
        return self._check_for_id_existence(id, node)

    async def find_by_ids(self, ids: Sequence[int]) -> Sequence[NodeModel]:
        """Read the present registry rows for a bounded set of identities.

        Args:
            ids: Requested registry identities.

        Returns:
            Stored rows for the identities that exist.
        """
        nodes = await self.repo.get_by_ids(ids) if ids else ()
        return nodes


class NodeWriteService(IDChecks[NodeModel]):
    entity = "Node"

    def __init__(self, repo: INodeRepository, cipher: INodeKeyCipher) -> None:
        self.repo = repo
        self.cipher = cipher

    @handle_conflicts
    @transactional
    async def create(self, data: NodeCreate) -> NodeModel:
        """Register a management endpoint and its supplied credentials."""
        key = None
        if data.api_key is not None:
            key = await self.cipher.seal(data.api_key)
            if key is None:
                raise ValidationException(
                    message="Node credential encryption is unavailable.",
                    message_code="node_credential_encryption_unavailable",
                    loc=["api_key"],
                )
        node = await self.repo.create(
            NodeModel(
                name=data.name,
                address=data.address,
                port=data.port,
                is_enabled=data.is_enabled,
                default_timeout=data.default_timeout,
                api_key_ciphertext=key,
                ca_pem=data.ca_pem,
            )
        )
        return node

    @handle_conflicts
    @transactional
    async def update(self, id: int, data: NodeUpdate) -> NodeModel:
        """Persist supplied settings, including explicit credential removal."""
        changes = self._check_not_empty_dict(data.to_row())
        if "api_key" in changes:
            key = None
            if data.api_key is not MISSING and data.api_key is not None:
                key = await self.cipher.seal(data.api_key)
                if key is None:
                    raise ValidationException(
                        message="Node credential encryption is unavailable.",
                        message_code="node_credential_encryption_unavailable",
                        loc=["api_key"],
                    )
            del changes["api_key"]
            changes["api_key_ciphertext"] = key
        node = await self.repo.update_by_id(id, changes)
        return self._check_for_id_existence(id, node)
