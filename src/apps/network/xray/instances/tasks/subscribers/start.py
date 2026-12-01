"""Consume committed Xray Start requests."""

from dishka import FromDishka
from faststream import AckPolicy
from papilio_tasks.apps.events.routers.nats import NatsRouter

from ...app.pipelines.start import StartPipeline
from ...domain.models.events import StartRequested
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
    event: StartRequested, *, pipeline: FromDishka[StartPipeline]
) -> None:
    """Run the committed operation identified by the event."""
    await pipeline.run(event.operation_id)
