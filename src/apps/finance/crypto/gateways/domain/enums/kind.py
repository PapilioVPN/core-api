"""Supported crypto payment providers."""

from enum import StrEnum


class GatewayKind(StrEnum):
    NOWPAYMENTS = "nowpayments"
    PLISIO = "plisio"
