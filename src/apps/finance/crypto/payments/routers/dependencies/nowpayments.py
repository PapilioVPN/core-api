"""Read the bounded signed NOWPayments request at the HTTP boundary."""

from http import HTTPStatus
from typing import Annotated

from dishka.integrations.fastapi import FromDishka, inject
from fastapi import Header, HTTPException, Request
from papilio.types.aliases import IdType

from ...app.interfaces.webhook import INowPaymentsWebhookService
from ...domain.dtos.confirm import InvoiceConfirmation

_MAX_BODY_BYTES = 16 * 1024


@inject
async def read_nowpayments_delivery(
    gateway_id: IdType,
    request: Request,
    webhooks: FromDishka[INowPaymentsWebhookService],
    signature: Annotated[str | None, Header(alias="x-nowpayments-sig")] = None,
) -> InvoiceConfirmation | None:
    """Pass the bounded request and its signature to the webhook service."""
    body = bytearray()
    async for chunk in request.stream():
        if len(body) + len(chunk) > _MAX_BODY_BYTES:
            raise HTTPException(
                status_code=HTTPStatus.REQUEST_ENTITY_TOO_LARGE
            )
        body.extend(chunk)
    evidence = await webhooks.read(gateway_id, bytes(body), signature)
    return evidence
