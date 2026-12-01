"""Native input types for this capability."""

from typing import Annotated

from papilio.types.aliases import BigIntType
from pydantic import Field

ByteCount = Annotated[BigIntType, Field(gt=0, strict=True)]
