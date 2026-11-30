"""Bind bank reference reads to the native request scope."""

from dishka import Provider, Scope, provide

from .app.interfaces.prefixes import IBankReaderService
from .app.services.prefixes import BankReaderService
from .infra.pg.repositories.prefixes import BankPrefixReader
from .infra.pg.repositories.records import BankRepository


class BankProvider(Provider):
    scope = Scope.REQUEST

    repo = provide(BankRepository)
    prefix_reader = provide(BankPrefixReader)
    query = provide(BankReaderService, provides=IBankReaderService)
