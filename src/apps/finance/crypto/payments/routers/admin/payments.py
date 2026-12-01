"""Search and read crypto payments and queue NOWPayments checks."""

from typing import Annotated

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Depends, Query
from papilio.api.responses.envelope import APIResponse
from papilio.api.responses.meta import PagerMeta, SortMeta
from papilio.types.aliases import IdType

from src.apps.core.access.auth.domain.enums.permissions import AdminPermission
from src.apps.core.access.auth.routers.dependencies.authorization import (
    require_admin,
)

from ...app.interfaces.nowpayments import IVerificationRequestService
from ...app.interfaces.search import IPaymentSearchService
from ...app.interfaces.services import IPaymentService
from ...domain.dtos.nowpayments import VerifyPayment
from ...domain.dtos.search import PaymentSearch
from ...domain.enums.sort import PaymentSort
from ..mappers.filters import PaymentFilterOutputMapper
from ..schemas.payments import PaymentOutput, VerifyAccepted
from ..schemas.search import PaymentMeta

router = APIRouter(
    prefix="/admin/crypto/payments",
    route_class=DishkaRoute,
)


@router.get("", dependencies=[Depends(require_admin("finance"))])
async def get_payments(
    data: Annotated[PaymentSearch, Query()],
    service: FromDishka[IPaymentSearchService],
) -> APIResponse[PaymentOutput, PaymentMeta]:
    page = await service.search(data)
    options = await service.get_options()
    return APIResponse[PaymentOutput, PaymentMeta](
        success=True,
        data=PaymentOutput.from_objs(page.items),
        meta=PaymentMeta(
            pager=PagerMeta.from_total(
                data.page, data.per_page, page.total_items
            ),
            filters=PaymentFilterOutputMapper.build(options),
            sorts=SortMeta.of(PaymentSort),
        ),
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
