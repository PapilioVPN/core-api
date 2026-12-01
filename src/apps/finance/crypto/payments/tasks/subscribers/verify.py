"""Run committed NOWPayments checks."""

from dishka import FromDishka
from faststream import AckPolicy
from papilio_tasks.apps.events.routers.nats import NatsRouter

from ...app.interfaces.nowpayments import INowPaymentsVerifyService
from ...domain.models.events import VerificationRequested
from ...infra.broker.config import BrokerConfig
from ...infra.broker.publishers import verification_requested

router = NatsRouter()


@router.subscriber(
    publisher=verification_requested,
    durable=BrokerConfig.verification_durable,
    pull_sub=True,
    ack_policy=AckPolicy.NACK_ON_ERROR,
)
async def verify_requested(
    event: VerificationRequested,
    *,
    pipeline: FromDishka[INowPaymentsVerifyService],
) -> None:
    """Check the provider payment associated with the requested invoice."""
    await pipeline.verify(event.payment_id, event.provider_payment_id)
