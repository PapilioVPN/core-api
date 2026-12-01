"""Identifiers accepted by the Node Xray instance configuration."""

from typing import Annotated

from pydantic import StringConstraints

type InstanceID = Annotated[
    str, StringConstraints(pattern=r"^[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?$")
]
