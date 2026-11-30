"""PostgreSQL contracts consumed by the application services."""

from typing import Protocol

from src.apps.shop.wallets.transactions.domain.models.db import (
    WalletTransactionModel,
)


class IWalletTransactionRepository(Protocol):
    async def create(
        self, data: WalletTransactionModel
    ) -> WalletTransactionModel: ...

    async def find(
        self, customer_id: int, transaction_id: int
    ) -> WalletTransactionModel | None: ...
