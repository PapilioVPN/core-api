"""Post a movement and update the wallet atomically."""

from typing import Protocol

from src.apps.shop.wallets.transactions.domain.dtos.post import TransactionPost
from src.apps.shop.wallets.transactions.domain.models.db import (
    WalletTransactionModel,
)


class IWalletCreditService(Protocol):
    async def credit(
        self, customer_id: int, data: TransactionPost
    ) -> WalletTransactionModel: ...


class IWalletDebitService(Protocol):
    async def debit(
        self, customer_id: int, data: TransactionPost
    ) -> WalletTransactionModel: ...
