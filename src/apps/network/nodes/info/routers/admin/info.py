"""Read a live host snapshot for the selected node."""

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Depends, Response
from papilio.api.responses.envelope import APIResponse
from papilio.types.aliases import IdType

from src.apps.core.access.auth.routers.dependencies.authorization import (
    require_admin,
)

from ...app.pipelines.read import InfoPipeline
from ..schemas.host import HostOutput, InfoResponse

router = APIRouter(
    prefix="/admin/nodes/{id:int}/info",
    route_class=DishkaRoute,
    dependencies=[Depends(require_admin("network"))],
)


@router.get("")
async def get_info(
    id: IdType, response: Response, info: FromDishka[InfoPipeline]
) -> APIResponse[HostOutput, None]:
    result = await info.read(id)
    output = InfoResponse.from_result(result)
    response.status_code = output.status_code
    response.headers["Cache-Control"] = "no-store"
    return output
