"""Stored or projected data for this capability."""

from dataclasses import dataclass

from papilio.schemas.results import PagedType

from src.apps.finance.crypto.gateways.domain.enums.kind import GatewayKind
from src.apps.finance.crypto.gateways.domain.models.db import GatewayModel


@dataclass(frozen=True, slots=True)
class GatewayOptions:
    kinds: dict[GatewayKind, int]
    states: dict[bool, int]


@dataclass(frozen=True, slots=True)
class GatewaySearchResult:
    page: PagedType[GatewayModel]
    options: GatewayOptions
