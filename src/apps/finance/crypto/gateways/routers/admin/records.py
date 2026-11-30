"""Manage crypto gateway accounts in the Finance panel."""

from typing import Annotated

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Depends, Query
from papilio.api.responses.envelope import APIResponse
from papilio.api.responses.meta import PagerMeta
from papilio.types.aliases import IdType

from src.apps.core.access.auth.routers.dependencies.authorization import (
    require_admin,
)
from src.apps.finance.crypto.gateways.domain.dtos.crud import (
    GatewayCreate,
    GatewayList,
    GatewayUpdate,
)

from ...app.interfaces.services import IGatewayService
from ...app.services.create import CreateGatewayService
from ...app.services.search import GatewaySearchService
from ..schemas.records import GatewayOutput
from ..schemas.search import GatewayMeta, filters

router = APIRouter(
    prefix="/admin/crypto/gateways",
    route_class=DishkaRoute,
    dependencies=[Depends(require_admin("finance"))],
)


@router.post("", status_code=201)
async def post_gateway(
    data: GatewayCreate, service: FromDishka[CreateGatewayService]
) -> APIResponse[GatewayOutput, None]:
    gateway = await service.create(data)
    output = GatewayOutput.from_obj(gateway)
    return APIResponse[GatewayOutput, None].from_data(output)


@router.get("")
async def get_gateways(
    data: Annotated[GatewayList, Query()],
    service: FromDishka[GatewaySearchService],
) -> APIResponse[GatewayOutput, GatewayMeta]:
    result = await service.search(data)
    return APIResponse[GatewayOutput, GatewayMeta](
        success=True,
        data=GatewayOutput.from_objs(result.page.items),
        meta=GatewayMeta(
            pager=PagerMeta.from_total(
                data.page, data.per_page, result.page.total_items
            ),
            filters=filters(result.options),
        ),
    )


@router.get("/{id:int}")
async def get_gateway(
    id: IdType, service: FromDishka[IGatewayService]
) -> APIResponse[GatewayOutput, None]:
    gateway = await service.get_by_id(id)
    output = GatewayOutput.from_obj(gateway)
    return APIResponse[GatewayOutput, None].from_data(output)


@router.patch("/{id:int}")
async def patch_gateway(
    id: IdType, data: GatewayUpdate, service: FromDishka[IGatewayService]
) -> APIResponse[GatewayOutput, None]:
    gateway = await service.update(id, data)
    output = GatewayOutput.from_obj(gateway)
    return APIResponse[GatewayOutput, None].from_data(output)
