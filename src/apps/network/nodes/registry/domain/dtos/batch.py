"""Pass validated node patches to the batch workflow."""

from dataclasses import dataclass

from .crud import NodeUpdate


@dataclass(frozen=True, slots=True)
class NodePatch:
    id: int
    changes: NodeUpdate
