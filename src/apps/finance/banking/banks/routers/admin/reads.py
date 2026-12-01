"""Read issuer metadata and resolve prefixes in the administrator panel."""

from typing import Annotated

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Depends, Query
from papilio.api.responses.envelope import APIResponse
from papilio.api.responses.meta import PagerMeta
from papilio.types.aliases import IdType, ListIdType

from src.apps.core.access.auth.routers.dependencies.authorization import (
    require_admin,
)
from src.apps.finance.banking.banks.domain.dtos.list import BankList
from src.apps.finance.banking.card_prefixes.domain.dtos.prefix import (
    CardPrefixType,
)

from ...app.interfaces.prefixes import IBankReaderService
from ..schemas.records import BankMatchOutput, BankOutput

router = APIRouter(
    prefix="/admin/banks",
    route_class=DishkaRoute,
    dependencies=[Depends(require_admin("shop"))],
)


@router.get("")
async def get_banks(
    query: Annotated[BankList, Query()], banks: FromDishka[IBankReaderService]
) -> APIResponse[BankOutput, PagerMeta]:
    page = await banks.list(query)
    return APIResponse[BankOutput, PagerMeta](
        success=True,
        data=BankOutput.from_objs(page.items),
        meta=PagerMeta.from_total(
            query.page, query.per_page, page.total_items
        ),
    )


@router.get("/batch")
async def get_banks_batch(
    ids: Annotated[ListIdType, Query()], banks: FromDishka[IBankReaderService]
) -> APIResponse[BankOutput, None]:
    rows = await banks.get_by_ids(ids)
    return APIResponse[BankOutput, None].from_data(BankOutput.from_objs(rows))


@router.get("/prefix/{prefix}")
async def get_bank_by_prefix(
    prefix: CardPrefixType, banks: FromDishka[IBankReaderService]
) -> APIResponse[BankMatchOutput, None]:
    match = await banks.get_by_prefix(prefix)
    output = BankMatchOutput(
        **match.bank.to_dict(), is_prefix_active=match.is_prefix_active
    )
    return APIResponse[BankMatchOutput, None].from_data(output)


@router.get("/{id:int}")
async def get_bank(
    id: IdType, banks: FromDishka[IBankReaderService]
) -> APIResponse[BankOutput, None]:
    bank = await banks.get_by_id(id)
    return APIResponse[BankOutput, None].from_data(BankOutput.from_obj(bank))
