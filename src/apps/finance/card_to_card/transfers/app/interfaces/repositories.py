"""PostgreSQL contracts consumed by the application services."""

from typing import Protocol

from papilio.schemas.results import PagedType

from src.apps.finance.card_to_card.transfers.domain.enums.source import (
    TransferSource,
)
from src.apps.finance.card_to_card.transfers.domain.models.db import (
    TransferModel,
)


class ITransferRepository(Protocol):
    async def create(self, data: TransferModel) -> TransferModel: ...

    async def get_by_id(self, id: int) -> TransferModel | None: ...

    async def list(
        self,
        *,
        amount: int | None,
        source: TransferSource | None,
        card_id: int | None,
        limit: int,
        offset: int,
    ) -> PagedType[TransferModel]: ...
