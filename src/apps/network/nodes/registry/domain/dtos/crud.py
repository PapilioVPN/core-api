"""Typed inputs for writing managed nodes."""

from typing import Annotated

from papilio.schemas.inputs import BaseDTO
from papilio.types.aliases import IntType
from pydantic import Field, SecretStr, StringConstraints
from pydantic_core import MISSING

from .types import SortPosition

DEFAULT_TIMEOUT = 10

type NodeName = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=55)
]
type NodeAddress = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=254)
]
type NodePort = Annotated[int, Field(strict=True, ge=1, le=65535)]
type NodeTimeout = Annotated[IntType, Field(strict=True, ge=3)]
type NodeCA = Annotated[str, StringConstraints(min_length=1, max_length=65536)]


class NodeCreate(BaseDTO):
    name: NodeName
    address: NodeAddress
    port: NodePort
    is_enabled: bool = True
    default_timeout: NodeTimeout = DEFAULT_TIMEOUT
    api_key: SecretStr | None = Field(default=None, repr=False)
    ca_pem: NodeCA | None = Field(default=None, repr=False)


class NodeUpdate(BaseDTO):
    name: NodeName | MISSING = MISSING
    address: NodeAddress | MISSING = MISSING
    port: NodePort | MISSING = MISSING
    is_enabled: bool | MISSING = MISSING
    default_timeout: NodeTimeout | MISSING = MISSING
    sort_order: SortPosition | None | MISSING = MISSING
    api_key: SecretStr | None | MISSING = Field(default=MISSING, repr=False)
    ca_pem: NodeCA | None | MISSING = Field(default=MISSING, repr=False)
