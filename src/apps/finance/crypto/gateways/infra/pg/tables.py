"""Discover crypto gateway accounts through Papilio."""

from papilio.infra.db.table import BaseTable

from src.apps.finance.crypto.gateways.domain.models.db import (
    ConfigModel,
    GatewayModel,
)


class CryptoGatewayTable(GatewayModel, BaseTable, table=True):
    pass


class CryptoConfigTable(ConfigModel, BaseTable, table=True):
    pass
