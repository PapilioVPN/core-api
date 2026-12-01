"""Read the bounded signed NOWPayments request at the HTTP boundary."""

from typing import Annotated

from dishka.integrations.fastapi import FromDishka, inject
from fastapi import Depends, Header
from papilio.types.aliases import IdType

from ...app.interfaces.webhook import INowPaymentsWebhookService
from ...domain.dtos.confirm import InvoiceConfirmation
from .body import read_body


@inject
async def read_nowpayments_delivery(
    gateway_id: IdType,
    body: Annotated[bytes, Depends(read_body)],
    webhooks: FromDishka[INowPaymentsWebhookService],
    signature: Annotated[str | None, Header(alias="x-nowpayments-sig")] = None,
) -> InvoiceConfirmation | None:
    """Pass the bounded request and its signature to the webhook service."""
    evidence = await webhooks.read(gateway_id, body, signature)
    return evidence
