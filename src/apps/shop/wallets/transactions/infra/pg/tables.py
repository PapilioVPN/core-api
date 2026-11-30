"""Discover the wallet transaction journal through Papilio."""

from papilio.infra.db.table import BaseTable

from src.apps.shop.wallets.transactions.domain.models.db import (
    WalletTransactionModel,
)


class WalletTransactionTable(WalletTransactionModel, BaseTable, table=True):
    pass
