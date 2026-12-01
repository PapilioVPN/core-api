"""Register the Xray instances gateway and live status pipeline."""

from dishka import Provider, Scope, provide

from .app.interfaces.gateway import IXrayGateway
from .app.pipelines.status import StatusPipeline
from .infra.grpc.client import XrayGateway


class InstancesProvider(Provider):
    scope = Scope.APP

    gateway = provide(XrayGateway, provides=IXrayGateway)
    status = provide(StatusPipeline)
