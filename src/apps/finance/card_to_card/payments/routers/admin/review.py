"""Review pending card payments."""

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Depends
from papilio.api.responses.envelope import APIResponse
from papilio.types.aliases import IdType

from src.apps.core.access.auth.routers.dependencies.authorization import (
    require_admin,
)

from ...app.interfaces.writes import IReviewPaymentService
from ...domain.dtos.review import CardPaymentReview
from ..schemas.payments import CardPaymentOutput

router = APIRouter(
    prefix="/admin/card-payments",
    route_class=DishkaRoute,
    dependencies=[Depends(require_admin("finance"))],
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
