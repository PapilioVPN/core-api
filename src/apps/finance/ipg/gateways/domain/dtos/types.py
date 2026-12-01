"""Native input types for this capability."""

from typing import Annotated

from pydantic import StringConstraints

type MerchantId = Annotated[
    str,
    StringConstraints(
        strict=True, min_length=1, max_length=255, pattern=r"^\S+$"
    ),
]
