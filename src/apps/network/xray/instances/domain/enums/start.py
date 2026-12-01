"""Durable Xray Start outcomes."""

from enum import StrEnum


class StartState(StrEnum):
    QUEUED = "queued"
    RUNNING = "running"
    READY = "ready"
    REJECTED = "rejected"
    UNKNOWN = "unknown"


class StartReason(StrEnum):
    NODE_CHANGED = "node_changed"
    NO_KEY = "node_key_unavailable"
    INSTANCE_NOT_FOUND = "xray_instance_not_found"
    REJECTED = "xray_start_rejected"
    TIMEOUT = "xray_start_timeout"
    UNCONFIRMED = "xray_start_unconfirmed"
    EXPIRED = "xray_start_expired"
