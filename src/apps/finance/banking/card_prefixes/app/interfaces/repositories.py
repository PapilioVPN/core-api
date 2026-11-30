"""PostgreSQL contracts consumed by the application services."""

from collections.abc import Mapping, Sequence
from typing import Protocol

from papilio.schemas.results import PagedType

from src.apps.finance.banking.card_prefixes.domain.models.db import (
    CardPrefixModel,
)


class ICardPrefixRepository(Protocol):
    async def create(self, data: CardPrefixModel) -> CardPrefixModel: ...

    async def find_by_prefix(self, prefix: str) -> CardPrefixModel | None: ...

    async def get_by_id(self, id: int) -> CardPrefixModel | None: ...

    async def get_by_ids(
        self, ids: Sequence[int]
    ) -> Sequence[CardPrefixModel]: ...

    async def get_by_prefixes(
        self, prefixes: Sequence[str]
    ) -> Sequence[CardPrefixModel]: ...

    async def list(
        self,
        *,
        limit: int,
        offset: int = 0,
        bank_id: int | None = None,
        is_active: bool | None = None,
    ) -> PagedType[CardPrefixModel]: ...

    async def remove_by_id(self, id: int) -> CardPrefixModel | None: ...

    async def update_by_id(
        self, id: int, changes: Mapping[str, object]
    ) -> CardPrefixModel | None: ...
