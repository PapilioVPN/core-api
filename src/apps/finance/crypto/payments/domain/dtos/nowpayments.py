"""Operator input for a NOWPayments status check."""

from typing import Annotated

from papilio.schemas.inputs import BaseDTO
from pydantic import Field


class VerifyPayment(BaseDTO):
    payment_id: Annotated[str, Field(pattern=r"^[0-9]{1,128}$")]
