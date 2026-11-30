"""PostgreSQL contracts consumed by the application services."""

from datetime import datetime
from typing import Protocol

from papilio.schemas.results import PagedType

from src.apps.finance.card_to_card.api_keys.domain.models.db import APIKeyModel


class IAPIKeyRepository(Protocol):
    async def create(self, data: APIKeyModel) -> APIKeyModel: ...

    async def find_active(
        self, digest: str, *, now: datetime
    ) -> APIKeyModel | None: ...

    async def get_by_id(self, id: int) -> APIKeyModel | None: ...

    async def list(
        self, *, limit: int, offset: int
    ) -> PagedType[APIKeyModel]: ...

    async def revoke(
        self, id: int, *, revoked_at: datetime
    ) -> APIKeyModel | None: ...
