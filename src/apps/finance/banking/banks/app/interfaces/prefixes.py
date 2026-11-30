"""Bank reference operations for the panel and payment card commands."""

from collections.abc import Sequence
from typing import Protocol

from papilio.schemas.results import PagedType

from src.apps.finance.banking.banks.domain.dtos.list import BankList
from src.apps.finance.banking.banks.domain.models.db import BankModel
from src.apps.finance.banking.banks.domain.models.prefix import BankMatch


class IBankReaderService(Protocol):
    async def get_by_id(self, id: int) -> BankModel: ...

    async def get_by_ids(self, ids: Sequence[int]) -> Sequence[BankModel]: ...

    async def find_by_prefix(self, prefix: str) -> BankMatch | None: ...

    async def get_by_prefix(self, prefix: str) -> BankMatch: ...

    async def list(self, query: BankList) -> PagedType[BankModel]: ...
