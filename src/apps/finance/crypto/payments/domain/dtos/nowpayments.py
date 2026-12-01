"""Operator input for a NOWPayments status check."""

from papilio.schemas.inputs import BaseDTO

from .types import NowPaymentsId


class VerifyPayment(BaseDTO):
    payment_id: NowPaymentsId
