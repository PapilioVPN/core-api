"""Stored states of the authenticated Node readiness check."""

from enum import StrEnum


class HealthStatus(StrEnum):
    UNCHECKED = "unchecked"
    REACHABLE = "reachable"
    UNAVAILABLE = "unavailable"
    TIMEOUT = "timeout"
    REJECTED = "rejected"
    UNSUPPORTED = "unsupported"
    FAILED = "failed"
