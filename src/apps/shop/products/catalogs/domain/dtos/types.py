"""The minimum price and validated rial amount for catalog offers."""

from typing import Annotated

from papilio.types.aliases import RialType
from pydantic import Field

MIN_PRICE = 10_000
Price = Annotated[RialType, Field(ge=MIN_PRICE, strict=True)]
