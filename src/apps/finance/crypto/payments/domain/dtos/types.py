"""Provider identifiers accepted by crypto payment operations."""

from typing import Annotated

from pydantic import Field

NowPaymentsId = Annotated[str, Field(pattern=r"^[0-9]{1,128}$")]
