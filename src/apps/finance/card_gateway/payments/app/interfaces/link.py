"""Contracts for hosted link creation and the provider client."""

from typing import Protocol

from pydantic import HttpUrl

from src.apps.finance.card_gateway.payments.domain.models.link import (
    LinkRequest,
    LinkResult,
)


class ICreateLinkService(Protocol):
    async def create(self, id: int, return_url: HttpUrl) -> LinkResult: ...


class IVarizaClient(Protocol):
    async def create(
        self, request: LinkRequest, return_url: HttpUrl
    ) -> LinkResult: ...
