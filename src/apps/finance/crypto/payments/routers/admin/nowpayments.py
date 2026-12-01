"""Verify one NOWPayments invoice through the Finance panel."""

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Depends
from papilio.api.responses.envelope import APIResponse
from papilio.types.aliases import IdType

from src.apps.core.access.auth.routers.dependencies.authorization import (
    require_admin,
)

from ...app.interfaces.nowpayments import INowPaymentsVerifyService
from ...domain.dtos.nowpayments import VerifyPayment
from ..schemas.verify import VerifyOutput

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
    output = VerifyOutput.from_obj(result)
    return APIResponse[VerifyOutput, None].from_data(output)
