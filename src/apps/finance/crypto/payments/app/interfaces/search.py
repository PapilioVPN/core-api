"""Application contracts for the Finance payment search."""

from typing import Protocol

from papilio.schemas.results import PagedType

from ...domain.dtos.search import PaymentSearch
from ...domain.models.db import PaymentModel
from ...domain.models.search import PaymentOptions, PaymentSearchResult


class IPaymentSearchReader(Protocol):
    async def search(
        self, data: PaymentSearch, *, limit: int, offset: int
    ) -> PagedType[PaymentModel]: ...

    async def options(self, q: str | None) -> PaymentOptions: ...


class IPaymentSearchService(Protocol):
    async def search(self, data: PaymentSearch) -> PaymentSearchResult: ...
