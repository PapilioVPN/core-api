"""Discover the card transfer API keys table through Papilio."""

from papilio.infra.db.table import BaseTable

from src.apps.finance.card_to_card.api_keys.domain.models.db import APIKeyModel


class CardAPIKeyTable(APIKeyModel, BaseTable, table=True):
    pass
