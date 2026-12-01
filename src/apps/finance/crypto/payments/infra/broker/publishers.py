"""Declare crypto payment publications."""

from papilio_tasks.apps.events.publishers.jetstream import publisher

from ...domain.models.events import PaymentConfirmed, VerificationRequested
from .config import BrokerConfig

payment_confirmed = publisher(
    PaymentConfirmed,
    subject=BrokerConfig.confirmed,
    stream=BrokerConfig.stream,
    outbox_key=BrokerConfig.confirmed,
)

verification_requested = publisher(
    VerificationRequested,
    subject=BrokerConfig.verification_requested,
    stream=BrokerConfig.stream,
    outbox_key=BrokerConfig.verification_requested,
)
