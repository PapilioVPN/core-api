"""Read the current state of one Xray instance from the panel."""

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Depends, Response
from papilio.types.aliases import IdType

from src.apps.core.access.auth.routers.dependencies.authorization import (
    require_admin,
)

from ...app.pipelines.status import StatusPipeline
from ...domain.dtos.types import InstanceID
from ..schemas.status import StatusResponse

router = APIRouter(
    prefix="/admin/nodes/{node_id:int}/xray/instances",
    route_class=DishkaRoute,
    dependencies=[Depends(require_admin("network"))],
)


@router.get("/{instance_id}/status")
async def get_status(
    node_id: IdType,
    instance_id: InstanceID,
    response: Response,
    instances: FromDishka[StatusPipeline],
) -> StatusResponse:
    result = await instances.read(node_id, instance_id)
    output = StatusResponse.from_result(result)
    response.status_code = output.status_code
    response.headers["Cache-Control"] = "no-store"
    return output
