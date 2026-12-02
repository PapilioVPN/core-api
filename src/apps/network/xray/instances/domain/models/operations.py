"""Materialized Xray operation target and execution outcome."""

from dataclasses import dataclass

from src.apps.network.nodes.registry.domain.models.db import NodeModel

from ..enums.operations import OperationReason, OperationState
from .db import XrayOperationModel


@dataclass(frozen=True, slots=True)
class OperationOutcome:
    state: OperationState
    reason: OperationReason | None = None
    applied_config_sha256: str | None = None


@dataclass(frozen=True, slots=True)
class OperationAttempt:
    operation: XrayOperationModel
    node: NodeModel
