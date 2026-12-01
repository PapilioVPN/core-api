"""Register the health repository, reader and check pipeline."""

from dishka import Provider, Scope, provide

from .app.interfaces.gateway import IHealthGateway
from .app.interfaces.repositories import IHealthRepository
from .app.pipelines.check import HealthPipeline
from .app.services.read import HealthService
from .infra.grpc.health import HealthGateway
from .infra.pg.repositories.health import HealthRepository


class HealthProvider(Provider):
    scope = Scope.REQUEST

    repo = provide(HealthRepository, provides=IHealthRepository)
    health = provide(HealthService)
    gateway = provide(HealthGateway, provides=IHealthGateway, scope=Scope.APP)
    check = provide(HealthPipeline, scope=Scope.APP)
