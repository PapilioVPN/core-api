"""Apply batch changes to the node registry from the panel."""

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Depends
from papilio.api.responses.envelope import APIResponse

from src.apps.core.access.auth.routers.dependencies.authorization import (
    require_admin,
)

from ...app.pipelines.batch import NodeBatchPipeline
from ...app.services.archive import NodeArchiveService
from ...domain.dtos.batch import NodeArchive, NodePatch
from ..schemas.batch import NodeBatchInput
from ..schemas.crud import NodeOutput

router = APIRouter(
    prefix="/admin/nodes/batch",
    route_class=DishkaRoute,
    dependencies=[Depends(require_admin("network"))],
)


@router.patch("")
async def patch_nodes(
    data: NodeBatchInput, nodes: FromDishka[NodeBatchPipeline]
) -> APIResponse[NodeOutput, None]:
    patches = [NodePatch(item.id, item.changes) for item in data.items]
    batch = await nodes.update(patches)
    return APIResponse[NodeOutput, None].from_data(
        [NodeOutput.from_node(node) for node in batch.items],
        errors=batch.errors,
    )


@router.delete("")
async def delete_nodes(
    data: NodeArchive, nodes: FromDishka[NodeArchiveService]
) -> APIResponse[NodeOutput, None]:
    batch = await nodes.archive_batch(data.ids)
    return APIResponse[NodeOutput, None].from_data(
        [NodeOutput.from_node(node) for node in batch.items],
        errors=batch.errors,
    )
