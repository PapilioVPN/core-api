"""Read display settings and rotate gateway credentials."""

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Depends
from papilio.api.responses.envelope import APIResponse
from papilio.types.aliases import IdType

from src.apps.core.access.auth.routers.dependencies.authorization import (
    require_admin,
)
from src.apps.finance.card_gateway.gateways.domain.enums.kind import (
    GatewayKind,
)

from ...app.interfaces.reader import IGatewayConfigReaderService
from ...app.interfaces.writes import IReplaceGatewayConfigService
from ...domain.dtos.configs import VarizaConfig
from ..schemas.configs import ConfigOutput
from ..schemas.outputs import GatewayOutput

router = APIRouter(
    prefix="/admin/card-gateways",
    route_class=DishkaRoute,
    dependencies=[Depends(require_admin("finance"))],
)


@router.get("/{key}/config")
async def get_config(
    key: GatewayKind, query: FromDishka[IGatewayConfigReaderService]
) -> APIResponse[ConfigOutput, None]:
    config = await query.get(key)
    output = ConfigOutput.from_obj(config.config | {"key": config.key})
    return APIResponse[ConfigOutput, None].from_data(output)


@router.put("/{id:int}/config")
async def put_config(
    id: IdType,
    data: VarizaConfig,
    command: FromDishka[IReplaceGatewayConfigService],
) -> APIResponse[GatewayOutput, None]:
    gateway = await command.replace(id, data)
    output = GatewayOutput.from_obj(gateway)
    return APIResponse[GatewayOutput, None].from_data(output)
