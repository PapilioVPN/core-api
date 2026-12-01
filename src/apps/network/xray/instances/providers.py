"""Register the Xray instances gateway and live status pipeline."""

from dishka import Provider, Scope, provide

from .app.interfaces.gateway import IXrayGateway
from .app.interfaces.repositories import IStartRepository
from .app.pipelines.start import StartPipeline
from .app.pipelines.status import StatusPipeline
from .app.services.start import StartService
from .infra.grpc.client import XrayGateway
from .infra.pg.repositories.start import StartRepository


class InstancesProvider(Provider):
    scope = Scope.APP

    gateway = provide(XrayGateway, provides=IXrayGateway)
    status = provide(StatusPipeline)
    start = provide(StartPipeline)
    repo = provide(
        StartRepository, provides=IStartRepository, scope=Scope.REQUEST
    )
    starts = provide(StartService, scope=Scope.REQUEST)
