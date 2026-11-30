"""Expose gateway metadata to the Finance panel."""

from datetime import datetime

from papilio.schemas.outputs import BaseOutput

from src.apps.finance.crypto.gateways.domain.enums.kind import GatewayKind


class GatewayOutput(BaseOutput):
    id: int
    kind: GatewayKind
    title: str
    icon_url: str | None
    is_active: bool
    min_amount: int | None
    max_amount: int | None
    created_at: datetime
    updated_at: datetime
