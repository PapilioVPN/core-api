"""Consume committed Xray Stop requests."""

from dishka import FromDishka
from faststream import AckPolicy
from papilio_tasks.apps.events.routers.nats import NatsRouter

from ...app.pipelines.operations import OperationPipeline
from ...domain.enums.operations import OperationAction
from ...domain.models.events import OperationRequested
from ...infra.broker.config import BrokerConfig
from ...infra.broker.publishers import stop_requested

router = NatsRouter()


@router.subscriber(
    publisher=stop_requested,
    durable=BrokerConfig.stop_durable,
    pull_sub=True,
    ack_policy=AckPolicy.NACK_ON_ERROR,
)
async def stop_instance(
    event: OperationRequested, *, pipeline: FromDishka[OperationPipeline]
) -> None:
    """Stop the instance identified by the committed operation."""
    await pipeline.run(event.operation_id, OperationAction.STOP)
