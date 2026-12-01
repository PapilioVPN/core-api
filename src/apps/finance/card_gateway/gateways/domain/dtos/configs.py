"""Validate the options accepted by Variza's payment-link API."""

from papilio.schemas.inputs import BaseDTO
from pydantic import Field, SecretStr

from .types import CardSelection, LinkExpiry


class VarizaLinkConfig(BaseDTO):
    api_key: SecretStr = Field(min_length=1, repr=False)
    card_last_4: CardSelection | None = None
    expires_in: LinkExpiry | None = None


class VarizaConfig(VarizaLinkConfig):
    webhook_secret: SecretStr = Field(min_length=1, repr=False)
