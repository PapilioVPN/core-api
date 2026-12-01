"""Read a verified Plisio callback at the HTTP boundary."""

from typing import Annotated

from dishka.integrations.fastapi import FromDishka, inject
from fastapi import Depends
from papilio.types.aliases import IdType

from ...app.interfaces.webhook import IPlisioWebhookService
from ...domain.dtos.confirm import InvoiceConfirmation
from .body import read_body


@inject
async def read_plisio_delivery(
    gateway_id: IdType,
    body: Annotated[bytes, Depends(read_body)],
    webhooks: FromDishka[IPlisioWebhookService],
) -> InvoiceConfirmation | None:
    evidence = await webhooks.read(gateway_id, body)
    return evidence
