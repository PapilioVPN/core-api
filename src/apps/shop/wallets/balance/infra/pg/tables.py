"""Discover customer wallet balances through Papilio."""

from papilio.infra.db.table import BaseTable

from src.apps.shop.wallets.balance.domain.models.db import WalletBalanceModel


class WalletBalanceTable(WalletBalanceModel, BaseTable, table=True):
    pass
