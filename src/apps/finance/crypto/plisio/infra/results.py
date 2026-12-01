"""Plisio response envelope and hosted invoice fields."""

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
