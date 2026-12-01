"""Card numbers accepted by the HTTP inputs."""

from typing import Annotated

from pydantic import AfterValidator

from src.apps.finance.banking.payment_cards.app.validators.number import (
    CardNumberValidator,
)
from src.apps.finance.banking.payment_cards.domain.dtos.types import (
    CardNumberType,
)

CheckedCardNumber = Annotated[
    CardNumberType, AfterValidator(CardNumberValidator.check)
]
