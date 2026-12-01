"""Outcomes of a live Node HostService request."""

from enum import StrEnum


class InfoStatus(StrEnum):
    OK = "ok"
    NOT_FOUND = "node_not_found"
    DISABLED = "node_disabled"
    NO_KEY = "node_key_unavailable"
    UNAVAILABLE = "node_info_unavailable"
    TIMEOUT = "node_info_timeout"
    REJECTED = "node_info_rejected"
    UNSUPPORTED = "node_info_unsupported"
    FAILED = "node_info_failed"


INFO_MESSAGES = {
    InfoStatus.NOT_FOUND: "Node was not found.",
    InfoStatus.DISABLED: "Enable this node before reading host information.",
    InfoStatus.NO_KEY: "Configure a usable Node API key.",
    InfoStatus.TIMEOUT: "Node did not respond.",
    InfoStatus.UNAVAILABLE: "Node host information is unavailable.",
    InfoStatus.REJECTED: "Node rejected the request.",
    InfoStatus.UNSUPPORTED: "Node does not support host information.",
    InfoStatus.FAILED: "Node host request failed.",
}
