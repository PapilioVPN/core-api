"""Typed execution outcome of an Xray Start RPC."""

from dataclasses import dataclass

from src.apps.network.nodes.registry.domain.models.db import NodeModel

from ..enums.start import StartReason, StartState
from .db import XrayStartOperationModel


@dataclass(frozen=True, slots=True)
class StartOutcome:
    state: StartState
    reason: StartReason | None = None
    applied_config_sha256: str | None = None


@dataclass(frozen=True, slots=True)
class StartAttempt:
    operation: XrayStartOperationModel
    node: NodeModel
