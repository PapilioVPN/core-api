"""Declare committed Xray operation publications."""

from papilio_tasks.apps.events.publishers.jetstream import publisher

from ...domain.models.events import OperationRequested
from .config import BrokerConfig

start_requested = publisher(
    OperationRequested,
    subject=BrokerConfig.start_requested,
    stream=BrokerConfig.stream,
    outbox_key=BrokerConfig.start_requested,
)

stop_requested = publisher(
    OperationRequested,
    subject=BrokerConfig.stop_requested,
    stream=BrokerConfig.stream,
    outbox_key=BrokerConfig.stop_requested,
)
