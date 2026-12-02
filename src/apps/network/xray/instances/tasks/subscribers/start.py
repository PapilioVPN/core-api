"""Consume committed Xray Start requests."""

from dishka import FromDishka
from faststream import AckPolicy
from papilio_tasks.apps.events.routers.nats import NatsRouter

from ...app.pipelines.operations import OperationPipeline
from ...domain.enums.operations import OperationAction
from ...domain.models.events import OperationRequested
from ...infra.broker.config import BrokerConfig
from ...infra.broker.publishers import start_requested

router = NatsRouter()


@router.subscriber(
    publisher=start_requested,
    durable=BrokerConfig.start_durable,
    pull_sub=True,
    ack_policy=AckPolicy.NACK_ON_ERROR,
)
async def start_instance(
    event: OperationRequested, *, pipeline: FromDishka[OperationPipeline]
) -> None:
    """Run the committed operation identified by the event."""
    await pipeline.run(event.operation_id, OperationAction.START)
