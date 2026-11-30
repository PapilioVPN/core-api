"""Cache operations for keyed transfer settings."""

from typing import Protocol

from src.apps.finance.card_to_card.settings.domain.enums.keys import (
    SettingsKey,
)
from src.apps.finance.card_to_card.settings.domain.models.db import (
    TransferSettingsModel,
)


class ITransferSettingsCache(Protocol):
    async def find(self, key: SettingsKey) -> TransferSettingsModel | None: ...

    async def store(
        self, settings: TransferSettingsModel, ttl: int
    ) -> None: ...

    async def forget(self, key: SettingsKey) -> None: ...


class ITransferSettingsCacheOwner(Protocol):
    @property
    def cache(self) -> ITransferSettingsCache: ...
