"""Read wallet movements by transaction ID and owner."""

from typing import Protocol

from src.apps.shop.wallets.transactions.domain.models.db import (
    WalletTransactionModel,
)


class IWalletTransactionService(Protocol):
    async def create(
        self, data: WalletTransactionModel
    ) -> WalletTransactionModel: ...

    async def find(
        self, customer_id: int, transaction_id: int
    ) -> WalletTransactionModel | None: ...
