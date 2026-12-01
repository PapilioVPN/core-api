"""Bound the panel's selection to one page of nodes."""

from papilio.schemas.inputs import BaseDTO
from papilio.types.aliases import IdType
from pydantic import Field


class InfoBatch(BaseDTO):
    ids: list[IdType] = Field(min_length=1, max_length=20)
