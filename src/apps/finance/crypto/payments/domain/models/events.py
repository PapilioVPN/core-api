"""Committed crypto payment events."""

from papilio.schemas.inputs import BaseDTO
from papilio.types.aliases import IdType

from ..dtos.types import NowPaymentsId


class PaymentConfirmed(BaseDTO):
    payment_id: IdType


class VerificationRequested(BaseDTO):
    payment_id: IdType
    provider_payment_id: NowPaymentsId
