"""Accept and track operator Xray Stops from the panel."""

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Depends, Response
from papilio.api.responses.envelope import APIResponse
from papilio.types.aliases import IdType

from src.apps.core.access.auth.routers.dependencies.authorization import (
    require_admin,
)

from ...app.services.operations import OperationService
from ...domain.dtos.operations import OperationRequest
from ...domain.dtos.types import InstanceID
from ...domain.enums.operations import OperationAction
from ..schemas.operations import OperationOutput

router = APIRouter(
    prefix="/admin/nodes/{node_id:int}/xray/instances/{instance_id}/stop-operations",
    route_class=DishkaRoute,
    dependencies=[Depends(require_admin("network"))],
)


@router.post("", status_code=202)
async def request_stop(
    node_id: IdType,
    instance_id: InstanceID,
    data: OperationRequest,
    operations: FromDishka[OperationService],
    response: Response,
) -> APIResponse[OperationOutput, None]:
    operation = await operations.request(
        node_id, instance_id, data, action=OperationAction.STOP
    )
    response.headers["Cache-Control"] = "no-store"
    return APIResponse[OperationOutput, None].from_data(
        OperationOutput.from_obj(operation)
    )


@router.get("/{id:int}")
async def get_stop(
    node_id: IdType,
    instance_id: InstanceID,
    id: IdType,
    operations: FromDishka[OperationService],
    response: Response,
) -> APIResponse[OperationOutput, None]:
    operation = await operations.get(
        node_id, instance_id, id, action=OperationAction.STOP
    )
    response.headers["Cache-Control"] = "no-store"
    return APIResponse[OperationOutput, None].from_data(
        OperationOutput.from_obj(operation)
    )
