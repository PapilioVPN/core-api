"""Apply a batch of display priorities from the administrator panel."""

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Depends
from papilio.api.responses.envelope import APIResponse

from src.apps.core.access.auth.routers.dependencies.authorization import (
    require_admin,
)

from ...app.services.order import NodeOrderService
from ...domain.dtos.order import NodeOrder
from ..schemas.crud import NodeOutput

router = APIRouter(
    prefix="/admin/nodes/order",
    route_class=DishkaRoute,
    dependencies=[Depends(require_admin("network"))],
)


@router.patch("")
async def patch_order(
    data: NodeOrder, order: FromDishka[NodeOrderService]
) -> APIResponse[NodeOutput, None]:
    nodes = await order.update(data)
    return APIResponse[NodeOutput, None].from_data(
        [NodeOutput.from_node(node) for node in nodes]
    )
