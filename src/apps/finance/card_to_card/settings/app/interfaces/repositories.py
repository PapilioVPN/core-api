"""PostgreSQL contracts consumed by the application services."""

from typing import Protocol

from src.apps.finance.card_to_card.settings.domain.enums.keys import (
    SettingsKey,
)
from src.apps.finance.card_to_card.settings.domain.models.db import (
    TransferSettingsModel,
)


class ITransferSettingsRepository(Protocol):
    async def find_by_key(
        self, key: SettingsKey
    ) -> TransferSettingsModel | None: ...

    async def save(
        self, data: TransferSettingsModel
    ) -> TransferSettingsModel: ...
