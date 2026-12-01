"""Native input types for this capability."""

from typing import Annotated

from papilio.types.aliases import RialType
from pydantic import Field

Amount = Annotated[RialType, Field(gt=0)]
