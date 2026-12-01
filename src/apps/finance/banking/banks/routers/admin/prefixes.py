"""Find the card issuer by prefix."""

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Depends
from papilio.api.responses.envelope import APIResponse

from src.apps.core.access.auth.routers.dependencies.authorization import (
    require_admin,
)
from src.apps.finance.banking.card_prefixes.domain.dtos.prefix import (
    CardPrefixType,
)

from ...app.interfaces.prefixes import IBankReaderService
from ..schemas.outputs import BankMatchOutput

router = APIRouter(
    prefix="/admin/banks",
    route_class=DishkaRoute,
    dependencies=[Depends(require_admin("shop"))],
)


@router.get("/prefix/{prefix}")
async def get_bank_by_prefix(
    prefix: CardPrefixType, banks: FromDishka[IBankReaderService]
) -> APIResponse[BankMatchOutput, None]:
    match = await banks.get_by_prefix(prefix)
    output = BankMatchOutput(
        **match.bank.to_dict(), is_prefix_active=match.is_prefix_active
    )
    return APIResponse[BankMatchOutput, None].from_data(output)
