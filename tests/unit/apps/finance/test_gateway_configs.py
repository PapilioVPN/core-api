"""Verify that each configuration uses its parent gateway's identity."""

import pytest
from sqlalchemy import Table

from src.apps.finance.card_gateway.gateways.infra.pg.tables import (
    CardGatewayConfigTable,
)
from src.apps.finance.crypto.gateways.infra.pg.tables import CryptoConfigTable
from src.apps.finance.ipg.gateways.infra.pg.tables import IPGConfigTable

pytestmark = pytest.mark.unit


@pytest.mark.parametrize(
    ("table", "target"),
    [
        (CardGatewayConfigTable.__table__, "tbl_card_gateways.id"),
        (CryptoConfigTable.__table__, "tbl_crypto_gateways.id"),
        (IPGConfigTable.__table__, "tbl_ipg_gateways.id"),
    ],
)
def test_config_primary_key_is_the_gateway(table: Table, target: str) -> None:
    assert list(table.primary_key.columns.keys()) == ["gateway_id"]
    assert {fk.target_fullname for fk in table.c.gateway_id.foreign_keys} == {
        target
    }
    assert set(table.c.keys()) == {
        "gateway_id",
        "config",
        "created_at",
        "updated_at",
    }
