"""Accept and track operator Xray Starts from the panel."""

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Depends, Response
from papilio.api.responses.envelope import APIResponse
from papilio.types.aliases import IdType

from src.apps.core.access.auth.routers.dependencies.authorization import (
    require_admin,
)

from ...app.services.start import StartService
from ...domain.dtos.start import StartRequest
from ...domain.dtos.types import InstanceID
from ..schemas.start import StartOutput

router = APIRouter(
    prefix="/admin/nodes/{node_id:int}/xray/instances/{instance_id}/start-operations",
    route_class=DishkaRoute,
    dependencies=[Depends(require_admin("network"))],
)


@router.post("", status_code=202)
async def request_start(
    node_id: IdType,
    instance_id: InstanceID,
    data: StartRequest,
    starts: FromDishka[StartService],
    response: Response,
) -> APIResponse[StartOutput, None]:
    operation = await starts.request(node_id, instance_id, data)
    response.headers["Cache-Control"] = "no-store"
    return APIResponse[StartOutput, None].from_data(
        StartOutput.from_obj(operation)
    )


@router.get("/{id:int}")
async def get_start(
    node_id: IdType,
    instance_id: InstanceID,
    id: IdType,
    starts: FromDishka[StartService],
    response: Response,
) -> APIResponse[StartOutput, None]:
    operation = await starts.get(node_id, instance_id, id)
    response.headers["Cache-Control"] = "no-store"
    return APIResponse[StartOutput, None].from_data(
        StartOutput.from_obj(operation)
    )
