"""Bound the work of one periodic collection pass."""

from papilio.schemas.inputs import BaseDTO
from pydantic import Field

SAMPLE_SECONDS = 300


class CollectPolicy(BaseDTO):
    limit: int = Field(default=16, ge=1, le=16)
