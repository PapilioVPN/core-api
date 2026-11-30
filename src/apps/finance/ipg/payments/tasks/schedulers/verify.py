"""Plan and process bounded IPG reconciliation batches."""

from asyncio import gather

from dishka import FromDishka
from papilio_tasks.apps.schedulers import TaskRouter

from src.apps.finance.ipg.payments.domain.models.verify import VerifyBatch

from ...app.pipelines.verify import VerifyPipeline
from ...domain.dtos.verify import VerifyPolicy, VerifyWork
from ...infra.broker.config import BrokerConfig
from ...infra.broker.tasks import VerifyJobs, check_payments, verify_payments
from ...routers.schemas.records import PaymentOutput

router = TaskRouter()


@router.task(verify_payments, schedule=BrokerConfig.verify_schedule)
async def verify(
    policy: VerifyPolicy, *, pipeline: FromDishka[VerifyPipeline]
) -> VerifyJobs:
    """Publish each selected group through the native worker broker."""
    batches = await pipeline.plan(policy)
    jobs = await gather(*(check_payments.enqueue(batch) for batch in batches))
    return tuple(
        (job.task_id, batch) for job, batch in zip(jobs, batches, strict=True)
    )


@router.task(check_payments)
async def check(
    work: VerifyWork, *, pipeline: FromDishka[VerifyPipeline]
) -> VerifyBatch[PaymentOutput]:
    """Check one group and record its matched bank references together."""
    result = await pipeline.run(work)
    return VerifyBatch(
        selected=result.selected,
        confirmed=tuple(
            PaymentOutput.model_validate(record) for record in result.confirmed
        ),
    )
