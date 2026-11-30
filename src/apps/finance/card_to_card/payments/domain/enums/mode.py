"""PaymentMode values."""

from enum import StrEnum


class PaymentMode(StrEnum):
    MANUAL = "manual"
    AUTO = "auto"
