"""Acknowledge an authenticated Plisio notification."""

from http import HTTPStatus
from typing import Annotated

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Depends, Response

from ...app.interfaces.confirm import IConfirmPaymentService
from ...domain.dtos.confirm import InvoiceConfirmation
from ..dependencies.plisio import read_plisio_delivery

router = APIRouter(prefix="/hooks/crypto/plisio", route_class=DishkaRoute)


@router.post("/{gateway_id:int}", response_class=Response)
async def post_plisio(
    evidence: Annotated[
        InvoiceConfirmation | None, Depends(read_plisio_delivery)
    ],
    payments: FromDishka[IConfirmPaymentService],
) -> Response:
    if evidence is not None:
        await payments.confirm(evidence)
    return Response(status_code=HTTPStatus.OK)
