"""Register, inspect and edit managed nodes in the administrator panel."""

from typing import Annotated

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Depends, Query
from papilio.api.responses.envelope import APIResponse
from papilio.types.aliases import IdType

from src.apps.core.access.auth.routers.dependencies.authorization import (
    require_admin,
)

from ...app.services.archive import NodeArchiveService
from ...app.services.crud import NodeService, NodeWriteService
from ...app.services.search import NodeSearchService
from ...domain.dtos.search import NodeSearch
from ..schemas.crud import NodeCreateInput, NodeOutput, NodeUpdateInput
from ..schemas.search import NodeMeta

router = APIRouter(
    prefix="/admin/nodes",
    route_class=DishkaRoute,
    dependencies=[Depends(require_admin("network"))],
)


@router.post("", status_code=201)
async def post_node(
    data: NodeCreateInput, nodes: FromDishka[NodeWriteService]
) -> APIResponse[NodeOutput, None]:
    node = await nodes.create(data)
    return APIResponse[NodeOutput, None].from_data(NodeOutput.from_node(node))


@router.get("")
async def get_nodes(
    data: Annotated[NodeSearch, Query()], nodes: FromDishka[NodeSearchService]
) -> APIResponse[NodeOutput, NodeMeta]:
    result = await nodes.search(data)
    return APIResponse[NodeOutput, NodeMeta](
        success=True,
        data=[NodeOutput.from_node(node) for node in result.page.items],
        meta=NodeMeta.from_result(data, result),
    )


@router.get("/{id:int}")
async def get_node(
    id: IdType, nodes: FromDishka[NodeService]
) -> APIResponse[NodeOutput, None]:
    node = await nodes.get_by_id(id)
    return APIResponse[NodeOutput, None].from_data(NodeOutput.from_node(node))


@router.patch("/{id:int}")
async def patch_node(
    id: IdType, data: NodeUpdateInput, nodes: FromDishka[NodeWriteService]
) -> APIResponse[NodeOutput, None]:
    node = await nodes.update(id, data)
    return APIResponse[NodeOutput, None].from_data(NodeOutput.from_node(node))


@router.delete("/{id:int}")
async def delete_node(
    id: IdType, nodes: FromDishka[NodeArchiveService]
) -> APIResponse[NodeOutput, None]:
    node = await nodes.archive(id)
    return APIResponse[NodeOutput, None].from_data(NodeOutput.from_node(node))
