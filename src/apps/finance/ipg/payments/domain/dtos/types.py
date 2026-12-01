"""Native input types for this capability."""

from typing import Annotated

from pydantic import AnyUrl, StringConstraints, UrlConstraints

type Description = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)
]
type CallbackURL = Annotated[AnyUrl, UrlConstraints(allowed_schemes=["https"])]
