"""Read a registered node's historical chart."""

from typing import Annotated

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Depends, Query
from papilio.api.responses.envelope import APIResponse
from papilio.types.aliases import IdType

from src.apps.core.access.auth.routers.dependencies.authorization import (
    require_admin,
)

from ...app.services.chart import ChartService
from ...domain.dtos.chart import ChartQuery
from ..schemas.chart import ChartMeta, PointOutput

router = APIRouter(
    prefix="/admin/nodes/{id:int}/stats",
    route_class=DishkaRoute,
    dependencies=[Depends(require_admin("network"))],
)


@router.get("")
async def get_stats(
    id: IdType,
    data: Annotated[ChartQuery, Query()],
    charts: FromDishka[ChartService],
) -> APIResponse[PointOutput, ChartMeta]:
    chart = await charts.read(id, data)
    return APIResponse[PointOutput, ChartMeta](
        success=True,
        data=PointOutput.from_objs(chart.points),
        meta=ChartMeta.from_chart(chart),
    )
