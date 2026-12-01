"""Manage catalogs and supply the panel with their selection data."""

from typing import Annotated

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Depends, Query
from papilio.api.responses.envelope import APIResponse
from papilio.types.aliases import IdType, ListIdType

from src.apps.core.access.auth.routers.dependencies.authorization import (
    require_admin,
)
from src.apps.shop.products.catalogs.app.interfaces.edit import (
    ICatalogCreateService,
    ICatalogUpdateService,
)
from src.apps.shop.products.catalogs.app.interfaces.reads import (
    ICatalogReaderService,
)
from src.apps.shop.products.catalogs.app.interfaces.services import (
    ICatalogService,
)
from src.apps.shop.products.catalogs.domain.dtos.create import CatalogCreate
from src.apps.shop.products.catalogs.domain.dtos.update import CatalogUpdate
from src.apps.shop.products.catalogs.routers.schemas.catalogs import (
    CatalogDetailOutput,
    CatalogOutput,
)

router = APIRouter(
    prefix="/admin/catalogs",
    route_class=DishkaRoute,
    dependencies=[Depends(require_admin("shop"))],
)


@router.post("", status_code=201)
async def post_catalog(
    data: CatalogCreate, command: FromDishka[ICatalogCreateService]
) -> APIResponse[CatalogOutput, None]:
    catalog = await command.create(data)
    output = CatalogOutput.from_obj(catalog)
    return APIResponse[CatalogOutput, None].from_data(output)


@router.get("/batch")
async def get_catalogs_batch(
    ids: Annotated[ListIdType, Query()],
    query: FromDishka[ICatalogReaderService],
) -> APIResponse[CatalogDetailOutput, None]:
    details = await query.get_by_ids(ids)
    return APIResponse[CatalogDetailOutput, None].from_data(
        CatalogDetailOutput.from_objs(details)
    )


@router.get("/{id:int}")
async def get_catalog(
    id: IdType, query: FromDishka[ICatalogReaderService]
) -> APIResponse[CatalogDetailOutput, None]:
    detail = await query.get_by_id(id)
    output = CatalogDetailOutput.from_obj(detail)
    return APIResponse[CatalogDetailOutput, None].from_data(output)


@router.patch("/{id:int}")
async def patch_catalog(
    id: IdType, data: CatalogUpdate, command: FromDishka[ICatalogUpdateService]
) -> APIResponse[CatalogOutput, None]:
    catalog = await command.update(id, data)
    output = CatalogOutput.from_obj(catalog)
    return APIResponse[CatalogOutput, None].from_data(output)


@router.delete("/{id:int}")
async def delete_catalog(
    id: IdType, catalogs: FromDishka[ICatalogService]
) -> APIResponse[CatalogOutput, None]:
    catalog = await catalogs.remove(id)
    return APIResponse[CatalogOutput, None].from_data(
        CatalogOutput.from_obj(catalog)
    )
