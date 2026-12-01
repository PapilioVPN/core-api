"""Register the live node info pipeline and its HostService gateway."""

from dishka import Provider, Scope, provide

from .app.interfaces.gateway import IInfoGateway
from .app.pipelines.read import InfoPipeline
from .infra.grpc.host import InfoGateway


class InfoProvider(Provider):
    scope = Scope.APP

    gateway = provide(InfoGateway, provides=IInfoGateway)
    info = provide(InfoPipeline)
