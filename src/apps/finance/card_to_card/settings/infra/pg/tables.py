"""Discover the card transfer settings table through Papilio."""

from papilio.infra.db.table import BaseTable

from src.apps.finance.card_to_card.settings.domain.models.db import (
    TransferSettingsModel,
)


class CardTransferSettingsTable(TransferSettingsModel, BaseTable, table=True):
    table_name = "tbl_card_transfer_settings"
