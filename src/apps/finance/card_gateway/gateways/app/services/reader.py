"""Read encrypted provider settings through the keyed cache."""

from papilio.tools.checks import Checks

from src.apps.finance.card_gateway.gateways.domain.enums.kind import (
    GatewayKind,
)
from src.apps.finance.card_gateway.gateways.domain.models.db import ConfigModel

from ..interfaces.cache import IGatewayConfigCache
from ..interfaces.configs import IConfigService


class GatewayConfigReaderService(Checks[ConfigModel]):
    entity = "GatewayConfig"
    ttl = 300

    def __init__(
        self, configs: IConfigService, cache: IGatewayConfigCache
    ) -> None:
        self.configs = configs
        self.cache = cache

    async def get(self, key: GatewayKind) -> ConfigModel:
        """Read one configuration by key through the panel cache.

        Args:
            key: Unique key for the provider's configuration.

        Returns:
            The stored record with encrypted credentials.

        Raises:
            NotFoundException: No configuration exists for this key.
        """
        config = await self.cache.find(key)
        if config is None:
            config = await self.configs.find_by_kind(key)
            config = self._check_for_existence("key", key, config)
            await self.cache.store(key, config, self.ttl)
        return config
