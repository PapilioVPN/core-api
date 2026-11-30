"""Local states of a cryptocurrency payment."""

from enum import StrEnum


class PaymentStatus(StrEnum):
    ISSUING = "issuing"
    PENDING = "pending"
    CONFIRMED = "confirmed"
    REJECTED = "rejected"
    EXPIRED = "expired"
    UNKNOWN = "unknown"
