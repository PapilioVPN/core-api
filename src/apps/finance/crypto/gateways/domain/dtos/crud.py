"""Validate gateway operations and panel search input."""

from typing import Annotated, Self

from papilio.errors.exceptions import ValidationException
from papilio.schemas.inputs import BaseDTO
from papilio.types.aliases import (
    MStrType,
    PageType,
    PerPageType,
    RialType,
    ValueType,
)
from pydantic import (
    ConfigDict,
    Field,
    HttpUrl,
    Secret,
    StrictBool,
    StringConstraints,
    model_validator,
)
from pydantic_core import MISSING

from src.apps.finance.crypto.gateways.domain.enums.kind import GatewayKind

type Credential = Annotated[
    str,
    StringConstraints(
        strict=True, min_length=1, max_length=255, pattern=r"^\S+$"
    ),
]


class GatewayConfig(BaseDTO):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)

    api_key: Secret[Credential] = Field(repr=False)
    ipn_secret: Secret[Credential] | None = Field(default=None, repr=False)


def check_limits(min_amount: int | None, max_amount: int | None) -> None:
    if (
        min_amount is not None
        and max_amount is not None
        and min_amount > max_amount
    ):
        raise ValidationException(
            message="Maximum amount must cover the minimum amount.",
            message_code="crypto_gateway_limits_invalid",
            loc=["max_amount"],
        )


def check_config(
    kind: GatewayKind, config: GatewayConfig, *, loc: list[str]
) -> None:
    if kind is GatewayKind.PLISIO and config.ipn_secret is not None:
        raise ValidationException(
            message="The IPN secret is only supported for NOWPayments.",
            message_code="crypto_gateway_ipn_secret_unsupported",
            loc=loc,
        )


type GatewayAmount = Annotated[RialType, Field(gt=0)]


class GatewayCreate(BaseDTO):
    kind: GatewayKind
    title: MStrType
    icon_url: HttpUrl | None = None
    is_active: StrictBool = False
    min_amount: GatewayAmount | None = None
    max_amount: GatewayAmount | None = None
    config: GatewayConfig

    @model_validator(mode="after")
    def check_terms(self) -> Self:
        check_limits(self.min_amount, self.max_amount)
        check_config(self.kind, self.config, loc=["config", "ipn_secret"])
        return self


class GatewayUpdate(BaseDTO):
    title: MStrType | MISSING = MISSING
    icon_url: HttpUrl | None | MISSING = MISSING
    is_active: StrictBool | MISSING = MISSING
    min_amount: GatewayAmount | None | MISSING = MISSING
    max_amount: GatewayAmount | None | MISSING = MISSING


class GatewayList(BaseDTO):
    page: PageType = 1
    per_page: PerPageType = 20
    q: ValueType | None = None
    kind: list[GatewayKind] | None = Field(
        default=None, min_length=1, max_length=2
    )
    is_active: bool | None = None
