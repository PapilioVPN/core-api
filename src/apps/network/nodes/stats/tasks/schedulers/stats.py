"""Collect and expire managed host history through Papilio Tasks."""

from collections.abc import Sequence

from dishka import FromDishka
from papilio_tasks.apps.schedulers import TaskRouter

from ...app.pipelines.collect import CollectPipeline
from ...app.services.prune import PruneService
from ...domain.dtos.collect import CollectPolicy
from ...domain.models.db import StatModel
from ...infra.broker.config import BrokerConfig
from ...infra.broker.tasks import collect_stats, prune_stats

router = TaskRouter()


@router.task(collect_stats, schedule=BrokerConfig.collect_schedule)
async def collect(
    policy: CollectPolicy, *, pipeline: FromDishka[CollectPipeline]
) -> Sequence[StatModel]:
    """Collect and commit one bounded batch."""
    result = await pipeline.collect(policy)
    return result


@router.task(prune_stats, schedule=BrokerConfig.prune_schedule)
async def prune(*, service: FromDishka[PruneService]) -> tuple[int, ...]:
    """Expire old samples in one batch."""
    removed = await service.prune()
    return removed
