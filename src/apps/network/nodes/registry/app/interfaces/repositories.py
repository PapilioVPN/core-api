"""Persistence operations used by the registry."""

from collections.abc import Mapping, Sequence
from typing import Protocol

from papilio.schemas.results import PagedType

from ...domain.dtos.search import NodeSearch
from ...domain.models.db import NodeModel


class INodeRepository(Protocol):
    async def create(self, data: NodeModel) -> NodeModel: ...

    async def get_by_id(self, id: int) -> NodeModel | None: ...

    async def get_by_ids(self, ids: Sequence[int]) -> Sequence[NodeModel]: ...

    async def update_by_id(
        self, id: int, changes: Mapping[str, object]
    ) -> NodeModel | None: ...

    async def archive_by_id(self, id: int) -> NodeModel | None: ...

    async def archive_by_ids(
        self, ids: Sequence[int]
    ) -> Sequence[NodeModel]: ...

    async def set_order(
        self, positions: Mapping[int, int | None]
    ) -> Sequence[NodeModel]: ...

    async def search(self, data: NodeSearch) -> PagedType[NodeModel]: ...

    async def count_states(self) -> dict[bool, int]: ...
