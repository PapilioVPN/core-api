"""Own the encrypted provider configuration records."""

from papilio.infra.db.tools.decorators import transactional
from papilio.tools.checks import Checks
from pydantic import JsonValue

from src.apps.finance.card_gateway.gateways.domain.enums.kind import (
    GatewayKind,
)
from src.apps.finance.card_gateway.gateways.domain.models.db import (
    ConfigModel,
    GatewayModel,
)

from ..decorators.configs import forget_cache
from ..interfaces.cache import IGatewayConfigCache
from ..interfaces.repositories import (
    IConfigRepository,
)


class ConfigService(Checks[ConfigModel]):
    entity = "GatewayConfig"

    def __init__(
        self, repo: IConfigRepository, cache: IGatewayConfigCache
    ) -> None:
        self.repo = repo
        self.cache = cache

    async def find(self, gateway_id: int) -> ConfigModel | None:
        """Read the authoritative record for the gateway, if saved."""
        config = await self.repo.find(gateway_id)
        return config

    async def find_active(self, gateway_id: int) -> ConfigModel | None:
        """Find the authoritative configuration of an active account."""
        config = await self.repo.find_active(gateway_id)
        return config

    async def find_by_kind(self, kind: GatewayKind) -> ConfigModel | None:
        """Find the configuration by the owning gateway's kind."""
        config = await self.repo.find_by_kind(kind)
        return config

    async def create(self, data: ConfigModel) -> ConfigModel:
        """Store the encrypted settings in the gateway creation transaction."""
        config = await self.repo.create(data)
        return config

    @forget_cache.one
    @transactional
    async def replace(
        self, gateway: GatewayModel, data: dict[str, JsonValue]
    ) -> ConfigModel:
        """Replace the existing configuration and evict it after commit."""
        config = await self.repo.replace(gateway.id, data)
        config = self._check_for_existence("gateway_id", gateway.id, config)
        return config
