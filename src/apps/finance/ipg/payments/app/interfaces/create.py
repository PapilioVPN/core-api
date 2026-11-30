"""Contracts for trusted internal IPG link creation."""

from typing import Protocol

from src.apps.finance.ipg.payments.domain.dtos.create import PaymentCreate
from src.apps.finance.ipg.payments.domain.models.link import (
    LinkRequest,
    PaymentLink,
    ProviderLink,
)
from src.apps.finance.ipg.payments.domain.models.verify import Verification


class ICreatePaymentService(Protocol):
    async def create(self, data: PaymentCreate) -> PaymentLink: ...


class IPGGateway(Protocol):
    async def create(self, request: LinkRequest) -> ProviderLink: ...

    async def verify(self, request: Verification) -> str | None: ...


class IZarinPalClient(IPGGateway, Protocol):
    pass


class IZibalClient(IPGGateway, Protocol):
    pass
