"""Read card payments and record operator decisions."""

from typing import Annotated

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Depends, Query
from papilio.api.responses.envelope import APIResponse
from papilio.api.responses.meta import PagerMeta
from papilio.types.aliases import IdType

from src.apps.core.access.auth.routers.dependencies.authorization import (
    require_admin,
)
from src.apps.finance.card_to_card.payments.domain.dtos.payments import (
    CardPaymentList,
)

from ...app.interfaces.search import ICardPaymentSearchService
from ...app.interfaces.services import ICardPaymentService
from ...app.interfaces.writes import IReviewPaymentService
from ...domain.dtos.review import CardPaymentReview
from ..schemas.filters import PaymentMeta, filters
from ..schemas.payments import CardPaymentOutput

router = APIRouter(
    prefix="/admin/card-payments",
    route_class=DishkaRoute,
    dependencies=[Depends(require_admin("finance"))],
)


@router.get("", response_model=APIResponse[CardPaymentOutput, PaymentMeta])
async def get_payments(
    query: Annotated[CardPaymentList, Query()],
    payments: FromDishka[ICardPaymentSearchService],
) -> APIResponse[CardPaymentOutput, PaymentMeta]:
    result = await payments.list(query)
    return APIResponse[CardPaymentOutput, PaymentMeta](
        success=True,
        data=CardPaymentOutput.from_objs(result.page.items),
        meta=PaymentMeta(
            pager=PagerMeta.from_total(
                query.page, query.per_page, result.page.total_items
            ),
            filters=filters(result.options),
        ),
    )


@router.get("/{id:int}")
async def get_payment(
    id: IdType, service: FromDishka[ICardPaymentService]
) -> APIResponse[CardPaymentOutput, None]:
    payment = await service.get_by_id(id)
    return APIResponse[CardPaymentOutput, None].from_data(
        CardPaymentOutput.from_obj(payment)
    )


@router.patch("/{id:int}/review")
async def patch_review(
    id: IdType,
    data: CardPaymentReview,
    command: FromDishka[IReviewPaymentService],
) -> APIResponse[CardPaymentOutput, None]:
    payment = await command.review(id, data)
    return APIResponse[CardPaymentOutput, None].from_data(
        CardPaymentOutput.from_obj(payment)
    )
