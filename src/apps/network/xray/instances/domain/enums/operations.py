"""Actions and durable outcomes for Xray instance operations."""

from enum import StrEnum


class OperationAction(StrEnum):
    START = "start"
    STOP = "stop"


class OperationState(StrEnum):
    QUEUED = "queued"
    RUNNING = "running"
    READY = "ready"
    STOPPED = "stopped"
    REJECTED = "rejected"
    UNKNOWN = "unknown"


class OperationReason(StrEnum):
    NODE_CHANGED = "node_changed"
    NO_KEY = "node_key_unavailable"
    INSTANCE_NOT_FOUND = "xray_instance_not_found"
    START_REJECTED = "xray_start_rejected"
    START_TIMEOUT = "xray_start_timeout"
    START_UNCONFIRMED = "xray_start_unconfirmed"
    START_EXPIRED = "xray_start_expired"
    STOP_REJECTED = "xray_stop_rejected"
    STOP_TIMEOUT = "xray_stop_timeout"
    STOP_UNCONFIRMED = "xray_stop_unconfirmed"
    STOP_EXPIRED = "xray_stop_expired"
