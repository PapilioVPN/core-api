"""Materialized link creation input and outcomes."""

from dataclasses import dataclass
from datetime import datetime

from src.apps.finance.card_gateway.gateways.domain.dtos.configs import (
    VarizaLinkConfig,
)
from src.apps.finance.card_gateway.payments.domain.enums.failure import (
    LinkFailure,
)


@dataclass(frozen=True, slots=True)
class Link:
    slug: str
    pay_url: str
    expires_at: datetime | None


@dataclass(frozen=True, slots=True)
class LinkRequest:
    amount: int
    config: VarizaLinkConfig


@dataclass(frozen=True, slots=True)
class LinkResult:
    link: Link | None = None
    failure: LinkFailure | None = None


@dataclass(frozen=True, slots=True)
class LinkPreparation:
    result: LinkResult
    request: LinkRequest | None = None
