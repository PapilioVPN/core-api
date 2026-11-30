"""Filter and page reusable subscription durations."""

from typing import Annotated

from papilio.schemas.inputs import BaseDTO
from papilio.types.aliases import IntType, PageType, PerPageType
from pydantic import Field


class DurationList(BaseDTO):
    page: PageType = 1
    per_page: PerPageType = 20
    days: Annotated[IntType, Field(gt=0)] | None = None
    min_days: Annotated[IntType, Field(gt=0)] | None = None
    max_days: Annotated[IntType, Field(gt=0)] | None = None
