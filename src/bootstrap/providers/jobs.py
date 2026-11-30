"""Build the native JetStream transport for scheduled jobs."""

from nats.js.api import RetentionPolicy, StreamConfig
from taskiq_nats import PullBasedJetStreamBroker

from src.settings.config import NatsConfig, SchedulerConfig


def create_scheduler_transport(
    nats: NatsConfig, settings: SchedulerConfig
) -> PullBasedJetStreamBroker:
    """Build the common transport without opening a connection."""
    return PullBasedJetStreamBroker(
        nats.servers,
        stream_name=settings.stream,
        subject=settings.subject,
        durable=settings.durable,
        stream_config=StreamConfig(retention=RetentionPolicy.WORK_QUEUE),
        connect_timeout=nats.connect_timeout,
    )
