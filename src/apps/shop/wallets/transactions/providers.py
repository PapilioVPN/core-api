"""Bind the wallet journal through native request-scoped providers."""

from dishka import AnyOf, Provider, Scope, provide

from src.apps.shop.wallets.transactions.app.interfaces.repositories import (
    IWalletTransactionRepository,
)

from .app.interfaces.post import IWalletCreditService, IWalletDebitService
from .app.interfaces.services import IWalletTransactionService
from .app.services.crud import WalletTransactionService
from .app.services.post import WalletCreditService, WalletDebitService
from .infra.pg.repositories.crud import WalletTransactionRepository


class WalletTransactionProvider(Provider):
    scope = Scope.REQUEST

    repo = provide(
        WalletTransactionRepository,
        provides=AnyOf[
            WalletTransactionRepository, IWalletTransactionRepository
        ],
    )
    service = provide(
        WalletTransactionService, provides=IWalletTransactionService
    )
    credit_command = provide(
        WalletCreditService, provides=IWalletCreditService
    )
    debit_command = provide(WalletDebitService, provides=IWalletDebitService)
