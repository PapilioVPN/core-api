"""Read card transfer settings with the panel cache."""

from src.apps.finance.card_to_card.settings.domain.enums.keys import (
    SettingsKey,
)
from src.apps.finance.card_to_card.settings.domain.models.db import (
    TransferSettingsModel,
)

from ..interfaces.cache import ITransferSettingsCache
from ..interfaces.services import ITransferSettingsService


class TransferSettingsReaderService:
    ttl = 300

    def __init__(
        self, settings: ITransferSettingsService, cache: ITransferSettingsCache
    ) -> None:
        self.settings = settings
        self.cache = cache

    async def get(self, key: SettingsKey) -> TransferSettingsModel:
        """Read the panel policy through the settings cache.

        Args:
            key: Settings record to read.

        Returns:
            The saved settings, or the defaults without persisting them.
        """
        settings = await self.cache.find(key)
        if settings is None:
            settings = await self.settings.find(key)
            if settings is not None:
                await self.cache.store(settings, self.ttl)
        return (
            settings
            if settings is not None
            else TransferSettingsModel(key=key)
        )
