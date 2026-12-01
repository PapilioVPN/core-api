"""Outcome of one independent node patch."""

from dataclasses import dataclass

from papilio.errors.exceptions import ValidationException

from .db import NodeModel


@dataclass(frozen=True, slots=True)
class PatchResult:
    node: NodeModel | None = None
    error: ValidationException | None = None
