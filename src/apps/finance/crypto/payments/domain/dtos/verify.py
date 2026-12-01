"""Bounds for one Plisio reconciliation pass and its queued work."""

from papilio.schemas.inputs import BaseDTO
from papilio.types.aliases import IdType
from pydantic import Field


class VerifyPolicy(BaseDTO):
    limit: int = Field(ge=1, le=100)
    workers: int = Field(ge=1, le=4)
    window_minutes: int = Field(ge=1, le=10080)
    cooldown_seconds: int = Field(default=60, ge=60, le=3600)


class VerifyWork(BaseDTO):
    ids: list[IdType] = Field(min_length=1, max_length=100)
