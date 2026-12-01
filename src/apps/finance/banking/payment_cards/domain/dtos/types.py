"""The native shape of a destination card number."""

from typing import Annotated

from papilio.types.aliases import ContentType
from pydantic import Field

CardNumberType = Annotated[
    ContentType,
    Field(min_length=16, max_length=16, pattern=r"^[0-9]{16}$"),
]
