"""Native input types for this capability."""

from typing import Annotated

from papilio.types.constants import INT32_MAX
from pydantic import Field

Digits = Annotated[int, Field(strict=True, ge=3, le=5)]
WindowMinutes = Annotated[int, Field(strict=True, gt=0, le=INT32_MAX)]
