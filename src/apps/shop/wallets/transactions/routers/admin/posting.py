"""Post direct wallet credits and debits from the administrator panel."""

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Depends
from papilio.api.responses.envelope import APIResponse
from papilio.types.aliases import IdType

from src.apps.core.access.auth.routers.dependencies.authorization import (
    require_admin,
)
from src.apps.shop.wallets.transactions.domain.dtos.post import TransactionPost

from ...app.interfaces.post import IWalletCreditService, IWalletDebitService
from ..schemas.transactions import TransactionOutput

router = APIRouter(
    prefix="/admin/wallets/{customer_id:int}",
    route_class=DishkaRoute,
    dependencies=[Depends(require_admin("shop"))],
)


@router.post("/credits", status_code=201)
async def post_credit(
    customer_id: IdType,
    data: TransactionPost,
    command: FromDishka[IWalletCreditService],
) -> APIResponse[TransactionOutput, None]:
    row = await command.credit(customer_id, data)
    output = TransactionOutput.from_obj(row)
    return APIResponse[TransactionOutput, None].from_data(output)


@router.post("/debits", status_code=201)
async def post_debit(
    customer_id: IdType,
    data: TransactionPost,
    command: FromDishka[IWalletDebitService],
) -> APIResponse[TransactionOutput, None]:
    row = await command.debit(customer_id, data)
    output = TransactionOutput.from_obj(row)
    return APIResponse[TransactionOutput, None].from_data(output)
