"""Native input types for this capability."""

from typing import Annotated, Literal

from pydantic import StringConstraints

type CardSelection = Annotated[
    str, StringConstraints(pattern=r"^(?:[0-9]{4}|random|variza)$")
]
type LinkExpiry = Literal["30m", "1h", "2h", "6h", "1d", "3d", "1w", "never"]
