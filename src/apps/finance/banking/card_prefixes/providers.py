"""Bind card prefix persistence and service to native request scope."""

from dishka import Provider, Scope, provide

from .app.interfaces.records import (
    ICardPrefixCreateService,
    ICardPrefixService,
    ICardPrefixUpdateService,
)
from .app.interfaces.repositories import (
    ICardPrefixRepository,
)
from .app.services.crud import CardPrefixService
from .app.services.edit import CardPrefixCreateService, CardPrefixUpdateService
from .infra.pg.repositories.crud import CardPrefixRepository


class CardPrefixProvider(Provider):
    scope = Scope.REQUEST

    repo = provide(CardPrefixRepository, provides=ICardPrefixRepository)
    service = provide(CardPrefixService, provides=ICardPrefixService)
    create_command = provide(
        CardPrefixCreateService, provides=ICardPrefixCreateService
    )
    update_command = provide(
        CardPrefixUpdateService, provides=ICardPrefixUpdateService
    )
