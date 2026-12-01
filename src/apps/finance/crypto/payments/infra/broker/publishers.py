"""Declare the crypto payment confirmation publication."""

from papilio_tasks.apps.events.publishers.jetstream import publisher

from ...domain.models.events import PaymentConfirmed
from .config import BrokerConfig

payment_confirmed = publisher(
    PaymentConfirmed,
    subject=BrokerConfig.confirmed,
    stream=BrokerConfig.stream,
    outbox_key=BrokerConfig.confirmed,
)
