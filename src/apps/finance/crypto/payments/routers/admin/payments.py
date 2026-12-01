"""Read crypto payments and queue NOWPayments checks from the Finance panel."""

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Depends
from papilio.api.responses.envelope import APIResponse
from papilio.types.aliases import IdType

from src.apps.core.access.auth.domain.enums.permissions import AdminPermission
from src.apps.core.access.auth.routers.dependencies.authorization import (
    require_admin,
)

from ...app.interfaces.nowpayments import IVerificationRequestService
from ...app.interfaces.services import IPaymentService
from ...domain.dtos.nowpayments import VerifyPayment
from ..schemas.payments import PaymentOutput, VerifyAccepted

router = APIRouter(
    prefix="/admin/crypto/payments",
    route_class=DishkaRoute,
)


@router.get("/{id:int}", dependencies=[Depends(require_admin("finance"))])
async def get_payment(
    id: IdType, service: FromDishka[IPaymentService]
) -> APIResponse[PaymentOutput, None]:
    payment = await service.get_by_id(id)
    output = PaymentOutput.from_obj(payment)
    return APIResponse[PaymentOutput, None].from_data(output)


@router.post(
    "/{id:int}/verify",
    status_code=202,
    dependencies=[
        Depends(require_admin("finance", permission=AdminPermission.UPDATE))
    ],
)
async def post_verify(
    id: IdType,
    data: VerifyPayment,
    service: FromDishka[IVerificationRequestService],
) -> APIResponse[VerifyAccepted, None]:
    payment = await service.request(id, data)
    output = VerifyAccepted(payment_id=payment.id)
    return APIResponse[VerifyAccepted, None].from_data(output)
