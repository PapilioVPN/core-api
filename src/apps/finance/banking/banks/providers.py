"""Bind bank reference reads to the native request scope."""

from dishka import AnyOf, Provider, Scope, provide

from src.apps.finance.banking.banks.app.interfaces.repositories import (
    IBankPrefixReader,
    IBankRepository,
)

from .app.interfaces.prefixes import IBankReaderService
from .app.services.prefixes import BankReaderService
from .infra.pg.repositories.prefixes import BankPrefixReader
from .infra.pg.repositories.records import BankRepository


class BankProvider(Provider):
    scope = Scope.REQUEST

    repo = provide(
        BankRepository, provides=AnyOf[BankRepository, IBankRepository]
    )
    prefix_reader = provide(BankPrefixReader, provides=IBankPrefixReader)
    query = provide(BankReaderService, provides=IBankReaderService)
