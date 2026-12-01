"""Panel inputs and write-only fields for the node registry."""

from datetime import datetime
from typing import Annotated, Self

from papilio.schemas.outputs import BaseOutput
from pydantic import AfterValidator, Field, SecretStr
from pydantic_core import MISSING

from ...app.validators.connection import NodeValidator
from ...domain.dtos.crud import NodeAddress, NodeCA, NodeCreate, NodeUpdate
from ...domain.models.db import NodeModel

type AddressInput = Annotated[
    NodeAddress, AfterValidator(NodeValidator.address)
]
type KeyInput = Annotated[SecretStr, AfterValidator(NodeValidator.api_key)]
type CAInput = Annotated[NodeCA, AfterValidator(NodeValidator.ca_pem)]


class NodeCreateInput(NodeCreate):
    address: AddressInput
    api_key: KeyInput | None = Field(default=None, repr=False)
    ca_pem: CAInput | None = Field(default=None, repr=False)


class NodeUpdateInput(NodeUpdate):
    address: AddressInput | MISSING = MISSING
    api_key: KeyInput | None | MISSING = Field(default=MISSING, repr=False)
    ca_pem: CAInput | None | MISSING = Field(default=MISSING, repr=False)


class NodeOutput(BaseOutput):
    id: int
    name: str
    address: str
    port: int
    is_enabled: bool
    default_timeout: int
    sort_order: int | None
    archived_at: datetime | None = None
    has_api_key: bool
    has_ca: bool
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_node(cls, node: NodeModel) -> Self:
        """Expose registry settings and the presence of stored credentials."""
        assert node.created_at is not None and node.updated_at is not None
        return cls(
            id=node.id,
            name=node.name,
            address=node.address,
            port=node.port,
            is_enabled=node.is_enabled,
            default_timeout=node.default_timeout,
            sort_order=node.sort_order,
            archived_at=node.archived_at,
            has_api_key=node.api_key_ciphertext is not None,
            has_ca=node.ca_pem is not None,
            created_at=node.created_at,
            updated_at=node.updated_at,
        )
