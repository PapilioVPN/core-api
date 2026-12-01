"""Refresh a bounded batch of nodes from the native Scheduler."""

from dishka import FromDishka
from papilio_tasks.apps.schedulers import TaskRouter

from ...app.pipelines.check import HealthPipeline
from ...domain.dtos.refresh import RefreshPolicy
from ...domain.models.check import HealthRefresh
from ...infra.broker.config import BrokerConfig
from ...infra.broker.tasks import refresh_health

router = TaskRouter()


@router.task(refresh_health, schedule=BrokerConfig.refresh_schedule)
async def refresh(
    policy: RefreshPolicy, *, health: FromDishka[HealthPipeline]
) -> HealthRefresh:
    """Run one periodic pass and return the actual stored observations."""
    result = await health.refresh(policy)
    return result
