"""PostgreSQL contracts consumed by the application services."""

from typing import Protocol

from src.apps.shop.wallets.balance.domain.models.db import WalletBalanceModel


class IWalletBalanceRepository(Protocol):
    async def create_zero(
        self, customer_id: int
    ) -> WalletBalanceModel | None: ...

    async def decrease(
        self, customer_id: int, amount: int
    ) -> WalletBalanceModel | None: ...

    async def find(self, customer_id: int) -> WalletBalanceModel | None: ...

    async def increase(
        self, customer_id: int, amount: int
    ) -> WalletBalanceModel | None: ...
