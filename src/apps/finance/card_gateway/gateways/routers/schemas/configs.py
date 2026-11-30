"""Public fields of a gateway configuration for the panel."""

from papilio.schemas.outputs import BaseOutput

from src.apps.finance.card_gateway.gateways.domain.enums.kind import (
    GatewayKind,
)

from ...domain.dtos.configs import CardSelection, LinkExpiry


class ConfigOutput(BaseOutput):
    key: GatewayKind
    card_last_4: CardSelection | None = None
    expires_in: LinkExpiry | None = None
