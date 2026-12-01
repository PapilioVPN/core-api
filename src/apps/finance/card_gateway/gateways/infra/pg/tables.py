"""Discover hosted card gateway accounts through Papilio."""

from papilio.infra.db.table import BaseTable

from src.apps.finance.card_gateway.gateways.domain.models.db import (
    ConfigModel,
    GatewayModel,
)


class CardGatewayTable(GatewayModel, BaseTable, table=True):
    pass


class CardGatewayConfigTable(ConfigModel, BaseTable, table=True):
    pass
