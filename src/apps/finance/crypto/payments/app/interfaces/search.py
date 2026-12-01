"""Application contracts for the Finance payment search."""

from typing import Protocol

from papilio.schemas.results import PagedType

from ...domain.dtos.search import PaymentSearch
from ...domain.models.db import PaymentModel
from ...domain.models.search import PaymentOptions


class IPaymentSearchService(Protocol):
    async def search(self, data: PaymentSearch) -> PagedType[PaymentModel]: ...

    async def get_options(self) -> PaymentOptions: ...
