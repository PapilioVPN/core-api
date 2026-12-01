"""Sort fields for the Finance payment search."""

from papilio.types.enums import FaStrEnum


class PaymentSort(FaStrEnum):
    ID = ("id", "شناسه")
    AMOUNT = ("amount", "مبلغ")
    CREATED_AT = ("created_at", "زمان ثبت")
