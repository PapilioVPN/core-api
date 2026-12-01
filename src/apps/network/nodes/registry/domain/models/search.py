"""The filtered page and available states in the node registry."""

from dataclasses import dataclass

from papilio.schemas.results import PagedType

from .db import NodeModel


@dataclass(frozen=True, slots=True)
class NodeSearchResult:
    page: PagedType[NodeModel]
    states: dict[bool, int]
