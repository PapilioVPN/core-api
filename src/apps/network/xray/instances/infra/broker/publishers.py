"""Declare committed Xray Start publications."""

from papilio_tasks.apps.events.publishers.jetstream import publisher

from ...domain.models.events import StartRequested
from .config import BrokerConfig

start_requested = publisher(
    StartRequested,
    subject=BrokerConfig.start_requested,
    stream=BrokerConfig.stream,
    outbox_key=BrokerConfig.start_requested,
)
