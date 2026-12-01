"""Filters for the Finance payment search."""

from papilio.schemas.inputs import BaseDTO
from papilio.types.aliases import (
    IdType,
    PageType,
    PerPageType,
    RialType,
    ValueType,
)
from papilio.types.enums import SortOrder
from pydantic import AwareDatetime, Field

from ..enums.sort import PaymentSort
from ..enums.status import PaymentStatus


class PaymentSearch(BaseDTO):
    q: ValueType | None = None
    gateway_id: list[IdType] | None = Field(
        default=None, min_length=1, max_length=100
    )
    status: list[PaymentStatus] | None = Field(
        default=None, min_length=1, max_length=100
    )
    min_amount: RialType | None = None
    max_amount: RialType | None = None
    since: AwareDatetime | None = None
    until: AwareDatetime | None = None
    sort_by: PaymentSort = PaymentSort.ID
    sort_order: SortOrder = SortOrder.DESC
    page: PageType = 1
    per_page: PerPageType = 20
