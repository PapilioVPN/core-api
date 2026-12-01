"""Bind node history to native request and app resources."""

from dishka import Provider, Scope, provide

from .app.interfaces.repositories import IStatsRepository
from .app.pipelines.collect import CollectPipeline
from .app.services.chart import ChartService
from .app.services.prune import PruneService
from .infra.pg.repositories.stats import StatsRepository


class StatsProvider(Provider):
    scope = Scope.REQUEST

    repo = provide(StatsRepository, provides=IStatsRepository)
    chart = provide(ChartService)
    prune = provide(PruneService)
    collect = provide(CollectPipeline, scope=Scope.APP)
