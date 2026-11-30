"""Bind card transfer settings and their panel cache."""

from dishka import AnyOf, Provider, Scope, provide

from .app.interfaces.cache import ITransferSettingsCache
from .app.interfaces.repositories import (
    ITransferSettingsRepository,
)
from .app.interfaces.services import (
    ITransferSettingsReaderService,
    ITransferSettingsService,
)
from .app.services.crud import TransferSettingsService
from .app.services.reader import TransferSettingsReaderService
from .infra.pg.repositories.crud import TransferSettingsRepository
from .infra.redis.store import TransferSettingsCache


class TransferSettingsProvider(Provider):
    scope = Scope.REQUEST

    repo = provide(
        TransferSettingsRepository,
        provides=AnyOf[
            TransferSettingsRepository, ITransferSettingsRepository
        ],
    )
    cache = provide(
        TransferSettingsCache, scope=Scope.APP, provides=ITransferSettingsCache
    )
    service = provide(
        TransferSettingsService, provides=ITransferSettingsService
    )
    reader = provide(
        TransferSettingsReaderService, provides=ITransferSettingsReaderService
    )
