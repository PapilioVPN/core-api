"""Read and edit automatic card transfer settings in the panel."""

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Depends
from papilio.api.responses.envelope import APIResponse

from src.apps.core.access.auth.routers.dependencies.authorization import (
    require_admin,
)
from src.apps.finance.card_to_card.settings.domain.dtos.settings import (
    TransferSettingsUpdate,
    TransferSettingsWrite,
)
from src.apps.finance.card_to_card.settings.domain.enums.keys import (
    SettingsKey,
)

from ...app.interfaces.services import (
    ITransferSettingsReaderService,
    ITransferSettingsService,
)
from ..schemas.settings import TransferSettingsOutput

router = APIRouter(
    prefix="/admin/card-to-card/settings",
    route_class=DishkaRoute,
    dependencies=[Depends(require_admin("finance"))],
)


@router.get("")
async def get_settings(
    reader: FromDishka[ITransferSettingsReaderService],
) -> APIResponse[TransferSettingsOutput, None]:
    settings = await reader.get(SettingsKey.GENERAL)
    output = TransferSettingsOutput.from_obj(settings)
    return APIResponse[TransferSettingsOutput, None].from_data(output)


@router.put("")
async def put_settings(
    data: TransferSettingsWrite,
    service: FromDishka[ITransferSettingsService],
) -> APIResponse[TransferSettingsOutput, None]:
    settings = await service.save(SettingsKey.GENERAL, data)
    output = TransferSettingsOutput.from_obj(settings)
    return APIResponse[TransferSettingsOutput, None].from_data(output)


@router.patch("")
async def patch_settings(
    data: TransferSettingsUpdate,
    service: FromDishka[ITransferSettingsService],
) -> APIResponse[TransferSettingsOutput, None]:
    settings = await service.update(SettingsKey.GENERAL, data)
    output = TransferSettingsOutput.from_obj(settings)
    return APIResponse[TransferSettingsOutput, None].from_data(output)
