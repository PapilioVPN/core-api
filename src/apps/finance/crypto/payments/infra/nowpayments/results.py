"""NOWPayments invoice response fields consumed by Core."""

from typing import Annotated

from pydantic import AnyUrl, BaseModel, Field, UrlConstraints


class Invoice(BaseModel):
    id: Annotated[
        str, Field(min_length=1, max_length=128, coerce_numbers_to_str=True)
    ]
    invoice_url: Annotated[
        AnyUrl, UrlConstraints(allowed_schemes=["https"], host_required=True)
    ]
