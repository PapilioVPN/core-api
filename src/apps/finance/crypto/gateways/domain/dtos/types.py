"""Native input types for this capability."""

from typing import Annotated

from papilio.types.aliases import (
    RialType,
)
from pydantic import (
    Field,
    StringConstraints,
)

type Credential = Annotated[
    str,
    StringConstraints(
        strict=True, min_length=1, max_length=255, pattern=r"^\S+$"
    ),
]
type GatewayAmount = Annotated[RialType, Field(gt=0)]
