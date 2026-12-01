"""Inputs for node batch changes."""

from dataclasses import dataclass
from typing import Annotated

from papilio.schemas.inputs import BaseDTO
from papilio.types.aliases import IdType
from pydantic import Field

from .crud import NodeUpdate


@dataclass(frozen=True, slots=True)
class NodePatch:
    id: int
    changes: NodeUpdate


class NodeArchive(BaseDTO):
    ids: list[Annotated[IdType, Field(strict=True)]] = Field(
        min_length=1, max_length=100
    )
