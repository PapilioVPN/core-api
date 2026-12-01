"""Stored node identity and operator-managed connection settings."""

from datetime import datetime

from papilio.infra.db.schema.entity import PersistenceEntity
from papilio.infra.db.schema.fields import (
    BigIntField,
    BoolField,
    CharField,
    IntField,
    TimestampField,
)
from sqlalchemy import Text, text
from sqlmodel import Field

from ..dtos.crud import DEFAULT_TIMEOUT


class NodeModel(PersistenceEntity):
    name: str = CharField(55)
    address: str = CharField(253)
    port: int = IntField()
    is_enabled: bool = BoolField(default=True)
    default_timeout: int = IntField(
        default=DEFAULT_TIMEOUT, server_default=text(str(DEFAULT_TIMEOUT))
    )
    sort_order: int | None = BigIntField(default=None, nullable=True)
    archived_at: datetime | None = TimestampField(default=None, nullable=True)
    connection_revision: int = BigIntField(default=1, server_default=text("1"))
    api_key_ciphertext: str | None = Field(
        nullable=True, default=None, repr=False, sa_type=Text
    )
    ca_pem: str | None = Field(
        nullable=True, default=None, repr=False, sa_type=Text
    )
