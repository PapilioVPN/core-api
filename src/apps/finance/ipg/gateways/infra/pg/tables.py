"""Discover online payment gateway accounts through Papilio."""

from papilio.infra.db.table import BaseTable
from sqlalchemy import ForeignKeyConstraint

from src.apps.finance.ipg.gateways.domain.models.db import (
    ConfigModel,
    GatewayModel,
)


class IPGGatewayTable(GatewayModel, BaseTable, table=True):
    pass


class IPGConfigTable(ConfigModel, BaseTable, table=True):
    __table_args__ = (
        ForeignKeyConstraint(["key"], ["tbl_ipg_gateways.kind"]),
    )
