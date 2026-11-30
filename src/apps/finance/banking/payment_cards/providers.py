"""Bind payment card commands, records and selection to the request scope."""

from dishka import AnyOf, Provider, Scope, provide

from .app.interfaces.edit import ICardCreateService, ICardUpdateService
from .app.interfaces.reads import ICardPickReader
from .app.interfaces.repositories import (
    IPaymentCardRepository,
)
from .app.interfaces.services import ICardIssuerService, IPaymentCardService
from .app.services.crud import PaymentCardService
from .app.services.edit import CardCreateService, CardUpdateService
from .app.services.issuer import CardIssuerService
from .infra.pg.repositories.crud import PaymentCardRepository
from .infra.pg.repositories.pick import CardPickReader


class CardProvider(Provider):
    scope = Scope.REQUEST

    repo = provide(
        PaymentCardRepository,
        provides=AnyOf[PaymentCardRepository, IPaymentCardRepository],
    )
    service = provide(PaymentCardService, provides=IPaymentCardService)
    issuer = provide(CardIssuerService, provides=ICardIssuerService)
    create_command = provide(CardCreateService, provides=ICardCreateService)
    update_command = provide(CardUpdateService, provides=ICardUpdateService)
    pick = provide(CardPickReader, provides=ICardPickReader)
