"""Xray lifecycle states and live-read outcomes."""

from enum import StrEnum


class InstanceState(StrEnum):
    UNKNOWN = "unknown"
    STOPPED = "stopped"
    STARTING = "starting"
    READY = "ready"
    STOPPING = "stopping"
    FAILED = "failed"


class ReadStatus(StrEnum):
    OK = "ok"
    NO_KEY = "node_key_unavailable"
    NOT_FOUND = "xray_instance_not_found"
    TIMEOUT = "xray_status_timeout"
    UNAVAILABLE = "xray_status_unavailable"
    REJECTED = "xray_status_rejected"
    UNSUPPORTED = "xray_status_unsupported"
    FAILED = "xray_status_failed"
