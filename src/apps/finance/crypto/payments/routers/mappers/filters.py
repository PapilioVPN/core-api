"""Map payment filter options to their panel response."""

from datetime import timedelta

from ...domain.enums.status import PaymentStatus
from ...domain.models.search import PaymentOptions
from ..schemas.search import (
    AmountOutput,
    FilterOutput,
    OptionOutput,
    TermOutput,
    TimeOutput,
)

_LABELS = {
    PaymentStatus.ISSUING: "در حال صدور",
    PaymentStatus.PENDING: "در انتظار پرداخت",
    PaymentStatus.CONFIRMED: "تأییدشده",
    PaymentStatus.REJECTED: "ردشده",
    PaymentStatus.EXPIRED: "منقضی‌شده",
    PaymentStatus.UNKNOWN: "نامشخص",
}


class PaymentFilterOutputMapper:
    @staticmethod
    def build(options: PaymentOptions) -> list[FilterOutput]:
        """Render checkbox choices and rial and UTC Unix-second bounds."""
        bounds = options.bounds
        upper = (
            bounds.last + timedelta(microseconds=1) if bounds.last else None
        )
        return [
            TermOutput(
                key="gateway_id",
                title="درگاه",
                options=OptionOutput.from_objs(options.gateways),
            ),
            TermOutput(
                key="status",
                title="وضعیت",
                options=[
                    OptionOutput(id=status, label=_LABELS[status], count=count)
                    for status in PaymentStatus
                    if (count := options.statuses.get(status)) is not None
                ],
            ),
            AmountOutput(minimum=bounds.min_amount, maximum=bounds.max_amount),
            TimeOutput(
                minimum=bounds.first.timestamp() if bounds.first else None,
                maximum=upper.timestamp() if upper else None,
            ),
        ]
