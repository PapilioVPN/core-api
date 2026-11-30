"""Authoritative card transfer settings reads and writes."""

from typing import Protocol

from src.apps.finance.card_to_card.settings.domain.dtos.settings import (
    TransferSettingsUpdate,
    TransferSettingsWrite,
)
from src.apps.finance.card_to_card.settings.domain.enums.keys import (
    SettingsKey,
)
from src.apps.finance.card_to_card.settings.domain.models.db import (
    TransferSettingsModel,
)


class ITransferSettingsService(Protocol):
    async def find(self, key: SettingsKey) -> TransferSettingsModel | None: ...

    async def save(
        self, key: SettingsKey, data: TransferSettingsWrite
    ) -> TransferSettingsModel: ...

    async def update(
        self, key: SettingsKey, data: TransferSettingsUpdate
    ) -> TransferSettingsModel: ...


class ITransferSettingsReaderService(Protocol):
    async def get(self, key: SettingsKey) -> TransferSettingsModel: ...
