"""Validated terms for issuing an internal IPG payment."""

from typing import Annotated

from papilio.schemas.inputs import BaseDTO
from papilio.types.aliases import RialType
from pydantic import Field

from src.apps.finance.ipg.gateways.domain.enums.kind import GatewayKind

from .types import CallbackURL, Description


class PaymentCreate(BaseDTO):
    kind: GatewayKind
    amount: Annotated[RialType, Field(gt=0, strict=True)]
    description: Description
    callback_url: CallbackURL
