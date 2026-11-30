from enum import StrEnum


class LinkFailure(StrEnum):
    NOT_FOUND = "not_found"
    GATEWAY_UNAVAILABLE = "gateway_unavailable"
    EXPIRED = "expired"
    INVALID_AMOUNT = "invalid_amount"
    INVALID_RETURN_URL = "invalid_return_url"
    REJECTED = "rejected"
    UNAVAILABLE = "unavailable"
    UNKNOWN = "unknown"
