"""Search and filter administrator audit history."""

from typing import Annotated

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Depends, Query
from papilio.api.responses.envelope import APIResponse

from src.apps.core.access.audit.app.services.search import AuditSearchService
from src.apps.core.access.audit.domain.dtos.search import AuditSearch
from src.apps.core.access.audit.routers.schemas.entries import AuditOutput
from src.apps.core.access.audit.routers.schemas.search import AuditMeta
from src.apps.core.access.auth.routers.dependencies.authorization import (
    require_admin,
)

router = APIRouter(
    prefix="/admin/audit",
    route_class=DishkaRoute,
    dependencies=[Depends(require_admin("audit"))],
)


@router.get("", response_model=APIResponse[AuditOutput, AuditMeta])
async def get_audit(
    data: Annotated[AuditSearch, Query()],
    query: FromDishka[AuditSearchService],
) -> APIResponse[AuditOutput, AuditMeta]:
    """Search operations and return collection-wide filter options."""
    result = await query.search(data)
    return APIResponse[AuditOutput, AuditMeta](
        success=True,
        data=AuditOutput.from_objs(result.page.items),
        meta=AuditMeta.from_result(data, result),
    )
