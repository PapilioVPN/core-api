"""Validate new subscription durations."""

from typing import Annotated

from papilio.schemas.inputs import BaseDTO
from papilio.types.aliases import IntType
from pydantic import Field

from src.apps.shop.products.durations.domain.enums.start import DurationStart


class DurationCreate(BaseDTO):
    days: Annotated[IntType, Field(gt=0, strict=True)]
    starts_on: DurationStart = DurationStart.READY
