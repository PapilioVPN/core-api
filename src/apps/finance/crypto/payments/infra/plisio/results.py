"""Plisio response envelope and hosted invoice fields."""

from decimal import Decimal
from typing import Annotated

from pydantic import AnyUrl, BaseModel, Field, JsonValue, UrlConstraints


class InvoiceResponse(BaseModel):
    status: str
    data: JsonValue = None


class Invoice(BaseModel):
    txn_id: Annotated[str, Field(min_length=1, max_length=128)]
    invoice_url: Annotated[
        AnyUrl, UrlConstraints(allowed_schemes=["https"], host_required=True)
    ]


class Notice(BaseModel):
    ipn_type: str
    status: str


class CompletedNotice(BaseModel):
    txn_id: Annotated[str, Field(min_length=1, max_length=128)]
    switch_id: Annotated[str, Field(max_length=128)] | None = None
    source_amount: Annotated[Decimal, Field(gt=0)]
    source_currency: Annotated[str, Field(min_length=1, max_length=12)]
