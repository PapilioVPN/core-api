"""Queue and check bounded Plisio payment groups."""

from asyncio import gather

from dishka import FromDishka
from papilio_tasks.apps.schedulers import TaskRouter

from ...app.pipelines.verify import VerifyPipeline
from ...domain.dtos.verify import VerifyPolicy, VerifyWork
from ...domain.models.verify import VerifyBatch
from ...infra.broker.config import BrokerConfig
from ...infra.broker.tasks import VerifyJobs, check_payments, verify_payments

router = TaskRouter()


@router.task(verify_payments, schedule=BrokerConfig.verify_schedule)
async def verify(
    policy: VerifyPolicy, *, pipeline: FromDishka[VerifyPipeline]
) -> VerifyJobs:
    """Dispatch one bounded selection through the native worker broker."""
    groups = await pipeline.plan(policy)
    jobs = await gather(*(check_payments.enqueue(group) for group in groups))
    return tuple(
        (job.task_id, group) for job, group in zip(jobs, groups, strict=True)
    )


@router.task(check_payments)
async def check(
    work: VerifyWork, *, pipeline: FromDishka[VerifyPipeline]
) -> VerifyBatch:
    """Check one worker group and return the actual payment outcomes."""
    result = await pipeline.run(work)
    return result
