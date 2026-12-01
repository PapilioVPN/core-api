"""Read options for the catalog editor."""

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Depends
from papilio.api.responses.envelope import APIResponse
from papilio.schemas.outputs import EnumOut
from papilio.types.aliases import PerPageType

from src.apps.core.access.auth.routers.dependencies.authorization import (
    require_admin,
)
from src.apps.shop.products.catalogs.app.interfaces.reads import (
    ICatalogFormService,
)
from src.apps.shop.products.catalogs.domain.enums.status import CatalogStatus
from src.apps.shop.products.catalogs.routers.schemas.form import (
    CatalogFormOutput,
    ChoicePage,
)
from src.apps.shop.products.durations.routers.schemas.outputs import (
    DurationOutput,
)
from src.apps.shop.products.services.routers.schemas.outputs import (
    ServiceOutput,
)
from src.apps.shop.products.volumes.routers.schemas.outputs import VolumeOutput

router = APIRouter(
    prefix="/admin/catalogs",
    route_class=DishkaRoute,
    dependencies=[Depends(require_admin("shop"))],
)


@router.get("/form")
async def get_catalog_form(
    query: FromDishka[ICatalogFormService], per_page: PerPageType = 20
) -> APIResponse[CatalogFormOutput, None]:
    form = await query.form(per_page)
    output = CatalogFormOutput(
        services=ChoicePage[ServiceOutput].from_obj(form.services),
        volumes=ChoicePage[VolumeOutput].from_obj(form.volumes),
        durations=ChoicePage[DurationOutput].from_obj(form.durations),
        per_page=per_page,
        statuses=EnumOut.of(CatalogStatus),
    )
    return APIResponse[CatalogFormOutput, None].from_data(output)
