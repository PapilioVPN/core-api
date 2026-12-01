"""Issue and revoke transfer webhook keys."""

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Depends, Response
from papilio.api.responses.envelope import APIResponse
from papilio.types.aliases import IdType

from src.apps.core.access.auth.routers.dependencies.authorization import (
    require_admin,
)
from src.apps.finance.card_to_card.api_keys.domain.dtos.keys import (
    APIKeyCreate,
)

from ...app.interfaces.services import IAPIKeyService
from ..schemas.keys import APIKeyIssuedOutput, APIKeyOutput

router = APIRouter(
    prefix="/admin/card-to-card/api-keys",
    route_class=DishkaRoute,
    dependencies=[Depends(require_admin("finance"))],
)


@router.post("", status_code=201)
async def post_key(
    data: APIKeyCreate,
    response: Response,
    service: FromDishka[IAPIKeyService],
) -> APIResponse[APIKeyIssuedOutput, None]:
    issued = await service.create(data)
    response.headers["Cache-Control"] = "no-store"
    output = APIKeyIssuedOutput.from_obj(issued)
    return APIResponse[APIKeyIssuedOutput, None].from_data(output)


@router.patch("/{id:int}/revoke")
async def revoke_key(
    id: IdType, service: FromDishka[IAPIKeyService]
) -> APIResponse[APIKeyOutput, None]:
    record = await service.revoke(id)
    output = APIKeyOutput.from_obj(record)
    return APIResponse[APIKeyOutput, None].from_data(output)
