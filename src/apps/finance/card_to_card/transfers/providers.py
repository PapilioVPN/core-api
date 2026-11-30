"""Bind incoming transfer persistence and service contracts."""

from dishka import AnyOf, Provider, Scope, provide

from .app.interfaces.repositories import (
    ITransferRepository,
)
from .app.interfaces.services import ITransferService
from .app.interfaces.writes import IAdminTransferService, IHookTransferService
from .app.services.admin import AdminTransferService
from .app.services.crud import TransferService
from .app.services.hook import HookTransferService
from .infra.pg.repositories.crud import TransferRepository


class CardTransferProvider(Provider):
    scope = Scope.REQUEST

    repo = provide(
        TransferRepository,
        provides=AnyOf[TransferRepository, ITransferRepository],
    )
    service = provide(TransferService, provides=ITransferService)
    admin = provide(AdminTransferService, provides=IAdminTransferService)
    hook = provide(HookTransferService, provides=IHookTransferService)
