"""Validate gateway operations and panel search input."""

from papilio.schemas.inputs import BaseDTO
from papilio.types.aliases import (
    MStrType,
    PageType,
    PerPageType,
    ValueType,
)
from pydantic import (
    ConfigDict,
    Field,
    HttpUrl,
    Secret,
    StrictBool,
)
from pydantic_core import MISSING

from src.apps.finance.crypto.gateways.domain.enums.kind import GatewayKind

from .types import Credential, GatewayAmount


class GatewayConfig(BaseDTO):
    model_config = ConfigDict(hide_input_in_errors=True)

    api_key: Secret[Credential] = Field(repr=False)
    ipn_secret: Secret[Credential] | None = Field(default=None, repr=False)


class GatewayCreate(BaseDTO):
    kind: GatewayKind
    title: MStrType
    icon_url: HttpUrl | None = None
    is_active: StrictBool = False
    min_amount: GatewayAmount | None = None
    max_amount: GatewayAmount | None = None
    config: GatewayConfig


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
