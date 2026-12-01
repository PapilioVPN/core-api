"""Bounds for one periodic pass of the node health scheduler."""

from papilio.schemas.inputs import BaseDTO
from pydantic import Field


class RefreshPolicy(BaseDTO):
    limit: int = Field(default=16, ge=1, le=16)
    cooldown_seconds: int = Field(default=60, ge=60, le=3600)
