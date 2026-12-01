"""Validate the same node PATCH body inside each selected item."""

from typing import Annotated

from papilio.schemas.inputs import BaseDTO
from papilio.types.aliases import IdType
from pydantic import Field

from .crud import NodeUpdateInput


class NodePatchInput(BaseDTO):
    id: Annotated[IdType, Field(strict=True)]
    changes: NodeUpdateInput


class NodeBatchInput(BaseDTO):
    items: list[NodePatchInput] = Field(min_length=1, max_length=100)
