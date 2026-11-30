"""Separate commands for operator and authenticated hook intake."""

from typing import Protocol

from src.apps.finance.card_to_card.transfers.domain.dtos.transfers import (
    AdminTransferCreate,
    HookTransferCreate,
)
from src.apps.finance.card_to_card.transfers.domain.models.db import (
    TransferModel,
)


class IAdminTransferService(Protocol):
    async def create(
        self, data: AdminTransferCreate, *, admin_id: int
    ) -> TransferModel: ...


class IHookTransferService(Protocol):
    async def create(
        self, data: HookTransferCreate, *, key_id: int
    ) -> TransferModel: ...
