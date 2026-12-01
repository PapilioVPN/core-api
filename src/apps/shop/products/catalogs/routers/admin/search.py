"""Catalog search and filter metadata for the full collection."""

from typing import Annotated

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Depends, Query
from papilio.api.responses.envelope import APIResponse
from papilio.api.responses.meta import PagerMeta, SortMeta

from src.apps.core.access.auth.routers.dependencies.authorization import (
    require_admin,
)
from src.apps.shop.products.catalogs.app.interfaces.reads import (
    ICatalogSearchService,
)
from src.apps.shop.products.catalogs.domain.dtos.search import CatalogSearch
from src.apps.shop.products.catalogs.domain.enums.sort import CatalogSort
from src.apps.shop.products.catalogs.routers.schemas.catalogs import (
    CatalogOutput,
)
from src.apps.shop.products.catalogs.routers.schemas.search import (
    CatalogMeta,
    filters,
)

router = APIRouter(
    prefix="/admin/catalogs",
    route_class=DishkaRoute,
    dependencies=[Depends(require_admin("shop"))],
)


@router.get("")
async def get_catalogs(
    data: Annotated[CatalogSearch, Query()],
    query: FromDishka[ICatalogSearchService],
) -> APIResponse[CatalogOutput, CatalogMeta]:
    result = await query.search(data)
    return APIResponse[CatalogOutput, CatalogMeta](
        success=True,
        data=CatalogOutput.from_objs(result.page.items),
        meta=CatalogMeta(
            pager=PagerMeta.from_total(
                data.page, data.per_page, result.page.total_items
            ),
            filters=filters(result.options),
            sorts=SortMeta.of(CatalogSort),
        ),
    )
