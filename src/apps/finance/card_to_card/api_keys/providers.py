"""Bind webhook key persistence and application operations."""

from dishka import AnyOf, Provider, Scope, provide

from .app.interfaces.repositories import (
    IAPIKeyRepository,
)
from .app.interfaces.services import IAPIKeyService
from .app.services.crud import APIKeyService
from .infra.pg.repositories.crud import APIKeyRepository


class CardAPIKeyProvider(Provider):
    scope = Scope.REQUEST

    repo = provide(
        APIKeyRepository, provides=AnyOf[APIKeyRepository, IAPIKeyRepository]
    )
    service = provide(APIKeyService, provides=IAPIKeyService)
