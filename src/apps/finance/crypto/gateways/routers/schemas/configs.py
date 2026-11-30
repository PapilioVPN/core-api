"""Public fields of a gateway configuration for the panel."""

from papilio.schemas.outputs import BaseOutput

from src.apps.finance.crypto.gateways.domain.enums.kind import GatewayKind


class ConfigOutput(BaseOutput):
    key: GatewayKind
    configured: bool
