"""Record incoming transfers and read them from the Finance panel."""

from typing import Protocol

from papilio.schemas.results import PagedType

from src.apps.finance.card_to_card.transfers.domain.dtos.transfers import (
    TransferList,
)
from src.apps.finance.card_to_card.transfers.domain.models.db import (
    TransferModel,
)


class ITransferService(Protocol):
    async def create(self, data: TransferModel) -> TransferModel: ...

    async def list(self, data: TransferList) -> PagedType[TransferModel]: ...

    async def get_by_id(self, id: int) -> TransferModel: ...
