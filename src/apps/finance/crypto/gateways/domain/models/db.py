"""Stored or projected data for this capability."""

from papilio.infra.db.dialects.postgresql import JSONBField
from papilio.infra.db.schema.entity import PersistenceEntity, TimestampEntity
from papilio.infra.db.schema.fields import (
    BigIntField,
    BoolField,
    CharField,
    EnumField,
    ForeignKeyField,
    TextField,
)
from pydantic import JsonValue

from src.apps.finance.crypto.gateways.domain.enums.kind import GatewayKind


class GatewayModel(PersistenceEntity):
    kind: GatewayKind = EnumField(GatewayKind, length=32, unique=True)
    title: str = CharField(55)
    icon_url: str | None = TextField(default=None, nullable=True)
    is_active: bool = BoolField(default=False)
    min_amount: int | None = BigIntField(nullable=True, default=None)
    max_amount: int | None = BigIntField(nullable=True, default=None)


class ConfigModel(TimestampEntity):
    gateway_id: int = ForeignKeyField(
        "tbl_crypto_gateways.id", primary_key=True
    )
    config: dict[str, JsonValue] = JSONBField()
