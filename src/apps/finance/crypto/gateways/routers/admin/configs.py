"""Read display settings and rotate gateway credentials."""

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Depends
from papilio.api.responses.envelope import APIResponse
from papilio.types.aliases import IdType

from src.apps.core.access.auth.routers.dependencies.authorization import (
    require_admin,
)
from src.apps.finance.crypto.gateways.domain.dtos.crud import GatewayConfig
from src.apps.finance.crypto.gateways.domain.enums.kind import GatewayKind

from ...app.services.configs import (
    GatewayConfigReaderService,
    ReplaceGatewayConfigService,
)
from ..schemas.configs import ConfigOutput
from ..schemas.records import GatewayOutput

router = APIRouter(
    prefix="/admin/crypto/gateways",
    route_class=DishkaRoute,
    dependencies=[Depends(require_admin("finance"))],
)


@router.get("/{key}/config")
async def get_config(
    key: GatewayKind, reader: FromDishka[GatewayConfigReaderService]
) -> APIResponse[ConfigOutput, None]:
    config = await reader.get(key)
    output = ConfigOutput(
        key=config.key, configured=bool(config.config.get("api_key"))
    )
    return APIResponse[ConfigOutput, None].from_data(output)


@router.put("/{id:int}/config")
async def put_config(
    id: IdType,
    data: GatewayConfig,
    service: FromDishka[ReplaceGatewayConfigService],
) -> APIResponse[GatewayOutput, None]:
    gateway = await service.replace(id, data)
    output = GatewayOutput.from_obj(gateway)
    return APIResponse[GatewayOutput, None].from_data(output)
