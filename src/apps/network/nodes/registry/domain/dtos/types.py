"""Input types for node display settings."""

from typing import Annotated

from papilio.types.aliases import BigIntType
from pydantic import Field

type SortPosition = Annotated[BigIntType, Field(strict=True)]
