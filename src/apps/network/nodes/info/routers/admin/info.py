"""Read a live host snapshot for the selected node."""

from typing import Annotated

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Depends, Query, Response
from papilio.api.responses.envelope import APIResponse
from papilio.types.aliases import IdType

from src.apps.core.access.auth.routers.dependencies.authorization import (
    require_admin,
)

from ...app.pipelines.read import InfoPipeline
from ...domain.dtos.batch import InfoBatch
from ..schemas.host import HostOutput, InfoResponse

router = APIRouter(
    prefix="/admin/nodes",
    route_class=DishkaRoute,
    dependencies=[Depends(require_admin("network"))],
)


@router.get("/{id:int}/info")
async def get_info(
    id: IdType, response: Response, info: FromDishka[InfoPipeline]
) -> APIResponse[HostOutput, None]:
    result = await info.read(id)
    output = InfoResponse.from_result(result)
    response.status_code = output.status_code
    response.headers["Cache-Control"] = "no-store"
    return output


@router.get("/info")
async def get_info_batch(
    data: Annotated[InfoBatch, Query()],
    response: Response,
    info: FromDishka[InfoPipeline],
) -> APIResponse[HostOutput, None]:
    result = await info.batch(data)
    response.headers["Cache-Control"] = "no-store"
    return APIResponse[HostOutput, None].from_data(
        HostOutput.from_objs(result.items), errors=result.errors
    )
