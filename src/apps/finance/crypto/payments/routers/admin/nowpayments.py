"""Verify one NOWPayments invoice through the Finance panel."""

from http import HTTPStatus

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Depends, HTTPException
from papilio.api.responses.envelope import APIResponse
from papilio.types.aliases import IdType

from src.apps.core.access.auth.routers.dependencies.authorization import (
    require_admin,
)

from ...app.interfaces.nowpayments import INowPaymentsVerifyService
from ...domain.dtos.nowpayments import VerifyPayment
from ..schemas.verify import PaymentOutput, VerifyOutput

router = APIRouter(
    prefix="/admin/crypto/payments",
    route_class=DishkaRoute,
    dependencies=[Depends(require_admin("finance"))],
)


@router.patch("/{id:int}/verify")
async def patch_verify(
    id: IdType,
    data: VerifyPayment,
    service: FromDishka[INowPaymentsVerifyService],
) -> APIResponse[VerifyOutput, None]:
    result = await service.verify(id, data)
    if result.provider_status is None:
        raise HTTPException(
            status_code=HTTPStatus.SERVICE_UNAVAILABLE,
            detail="NOWPayments status is temporarily unavailable.",
        )
    output = VerifyOutput(
        payment=PaymentOutput.from_obj(result.payment),
        provider_status=result.provider_status,
    )
    return APIResponse[VerifyOutput, None].from_data(output)
