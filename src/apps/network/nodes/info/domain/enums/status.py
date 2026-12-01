"""Outcomes of a live Node HostService request."""

from enum import StrEnum


class InfoStatus(StrEnum):
    OK = "ok"
    NO_KEY = "node_key_unavailable"
    UNAVAILABLE = "node_info_unavailable"
    TIMEOUT = "node_info_timeout"
    REJECTED = "node_info_rejected"
    UNSUPPORTED = "node_info_unsupported"
    FAILED = "node_info_failed"
