"""Expose bank time, intake time and authenticated provenance."""

from datetime import datetime

from papilio.schemas.outputs import BaseOutput

from src.apps.finance.card_to_card.transfers.domain.enums.source import (
    TransferSource,
)


class TransferOutput(BaseOutput):
    id: int
    amount: int
    card_id: int | None
    transferred_at: datetime | None
    created_at: datetime
    source: TransferSource
    source_id: int
