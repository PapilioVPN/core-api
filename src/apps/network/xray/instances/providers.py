"""Register Xray instance status and operation dependencies."""

from dishka import Provider, Scope, provide

from .app.interfaces.gateway import IXrayGateway
from .app.interfaces.repositories import IOperationRepository
from .app.pipelines.operations import OperationPipeline
from .app.pipelines.status import StatusPipeline
from .app.services.operations import OperationService
from .infra.grpc.client import XrayGateway
from .infra.pg.repositories.operations import OperationRepository


class InstancesProvider(Provider):
    scope = Scope.APP

    gateway = provide(XrayGateway, provides=IXrayGateway)
    status = provide(StatusPipeline)
    execution = provide(OperationPipeline)
    repo = provide(
        OperationRepository, provides=IOperationRepository, scope=Scope.REQUEST
    )
    operations = provide(OperationService, scope=Scope.REQUEST)
