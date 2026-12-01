"""NOWPayments invoice response fields consumed by Core."""

from decimal import Decimal
from typing import Annotated

from pydantic import AnyUrl, BaseModel, Field, UrlConstraints

ProviderReference = Annotated[
    str, Field(min_length=1, max_length=128, coerce_numbers_to_str=True)
]


class Invoice(BaseModel):
    id: ProviderReference
    invoice_url: Annotated[
        AnyUrl, UrlConstraints(allowed_schemes=["https"], host_required=True)
    ]


class Notice(BaseModel):
    payment_status: str
    invoice_id: ProviderReference | None = None


class FinishedNotice(BaseModel):
    invoice_id: ProviderReference
    payment_id: ProviderReference
    price_amount: Annotated[Decimal, Field(gt=0)]
    price_currency: Annotated[str, Field(min_length=1, max_length=12)]


class PaymentStatusResponse(Notice):
    payment_id: ProviderReference
    price_amount: Annotated[Decimal, Field(gt=0)]
    price_currency: Annotated[str, Field(min_length=1, max_length=12)]
    pay_amount: Annotated[Decimal, Field(gt=0)] | None = None
    actually_paid: Annotated[Decimal, Field(ge=0)] | None = None
