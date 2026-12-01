"""Native input types for this capability."""

from typing import Annotated

from pydantic import Field

NoteType = Annotated[str, Field(max_length=500)]
