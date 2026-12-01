"""Read and refresh the stored health of a managed node."""

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Depends
from papilio.api.responses.envelope import APIResponse
from papilio.types.aliases import IdType

from src.apps.core.access.auth.domain.enums.permissions import AdminPermission
from src.apps.core.access.auth.routers.dependencies.authorization import (
    require_admin,
)

from ...app.pipelines.check import HealthPipeline
from ...app.services.read import HealthService
from ..schemas.health import HealthOutput

router = APIRouter(
    prefix="/admin/nodes/{id:int}/health", route_class=DishkaRoute
)


@router.get("", dependencies=[Depends(require_admin("network"))])
async def get_health(
    id: IdType, health: FromDishka[HealthService]
) -> APIResponse[HealthOutput, None]:
    result = await health.get(id)
    return APIResponse[HealthOutput, None].from_data(
        HealthOutput.from_obj(result)
    )


@router.post(
    "",
    dependencies=[
        Depends(require_admin("network", permission=AdminPermission.UPDATE))
    ],
)
async def check_health(
    id: IdType, health: FromDishka[HealthPipeline]
) -> APIResponse[HealthOutput, None]:
    result = await health.check(id)
    return APIResponse[HealthOutput, None].from_data(
        HealthOutput.from_obj(result)
    )
