"""Materialized node targets for an independent collection phase."""

from dataclasses import dataclass

from src.apps.network.nodes.registry.domain.models.db import NodeModel


@dataclass(frozen=True, slots=True)
class StatTarget:
    node: NodeModel
    revision: int
