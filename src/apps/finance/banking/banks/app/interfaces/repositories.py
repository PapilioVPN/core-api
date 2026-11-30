"""PostgreSQL contracts consumed by the application services."""

from collections.abc import Sequence
from typing import Protocol

from papilio.schemas.results import PagedType

from src.apps.finance.banking.banks.domain.models.db import BankModel
from src.apps.finance.banking.banks.domain.models.prefix import BankMatch


class IBankPrefixReader(Protocol):
    async def find_by_prefix(self, prefix: str) -> BankMatch | None: ...


class IBankRepository(Protocol):
    async def get_by_id(self, id: int) -> BankModel | None: ...

    async def get_by_ids(self, ids: Sequence[int]) -> Sequence[BankModel]: ...

    async def list(
        self, *, limit: int, offset: int, q: str | None, is_active: bool | None
    ) -> PagedType[BankModel]: ...
