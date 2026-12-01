"""Accept the merchant credential provided by the payment provider."""

from papilio.schemas.inputs import BaseDTO
from pydantic import ConfigDict, Field, Secret

from .types import MerchantId


class GatewayConfig(BaseDTO):
    model_config = ConfigDict(hide_input_in_errors=True)

    merchant_id: Secret[MerchantId] = Field(repr=False)
