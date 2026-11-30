"""Forward committed bank transfer identities through the native Outbox."""

from papilio_tasks.apps.events.publishers.jetstream import publisher

from src.apps.finance.card_to_card.transfers.domain.models.events import (
    TransferCreated,
)

from .config import BrokerConfig

transfer_created = publisher(
    TransferCreated,
    subject=BrokerConfig.created,
    stream=BrokerConfig.stream,
    outbox_key=BrokerConfig.created,
)
