"""Discover the incoming card transfer table through Papilio."""

from papilio.infra.db.table import BaseTable

from src.apps.finance.card_to_card.transfers.domain.models.db import (
    TransferModel,
)


class CardTransferTable(TransferModel, BaseTable, table=True):
    pass
