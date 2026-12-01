"""Read and replace encrypted gateway configuration."""

from collections.abc import Sequence

from papilio.errors.exceptions import ValidationException
from papilio.infra.db.tools.decorators import transactional
from papilio.tools.checks import Checks
from pydantic import JsonValue

from src.apps.finance.crypto.gateways.domain.dtos.crud import GatewayConfig
from src.apps.finance.crypto.gateways.domain.enums.kind import GatewayKind
from src.apps.finance.crypto.gateways.domain.models.db import (
    ConfigModel,
    GatewayModel,
)

from ..decorators.configs import forget_cache
from ..interfaces.configs import (
    IConfigService,
    IGatewayConfigCache,
    IGatewayConfigCodec,
)
from ..interfaces.repositories import IConfigRepository
from ..interfaces.services import IGatewayService
from ..validators.gateways import GatewayValidator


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

    async def find_many(self, gateway_ids: set[int]) -> Sequence[ConfigModel]:
        """Read the saved configurations for the specified accounts.

        Args:
            gateway_ids: Distinct account IDs in the selected payment group.

        Returns:
            Current configuration records for the matching accounts.
        """
        configs = await self.repo.find_many(gateway_ids)
        return configs

    async def find_by_kind(self, kind: GatewayKind) -> ConfigModel | None:
        """Find the configuration by the owning gateway's kind."""
        config = await self.repo.find_by_kind(kind)
        return config

    async def find_for_gateway(
        self,
        gateway_id: int,
        kind: GatewayKind,
        *,
        is_active: bool | None = None,
    ) -> ConfigModel | None:
        """Find the configuration with its provider account filters."""
        config = await self.repo.find_for_gateway(
            gateway_id, kind, is_active=is_active
        )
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


class ReplaceGatewayConfigService:
    def __init__(
        self,
        gateways: IGatewayService,
        configs: IConfigService,
        codec: IGatewayConfigCodec,
    ) -> None:
        self.gateways = gateways
        self.configs = configs
        self.codec = codec

    async def replace(self, id: int, data: GatewayConfig) -> GatewayModel:
        """Seal the replacement credentials and update the account.

        Args:
            id: Gateway identity.
            data: Complete validated replacement settings.

        Returns:
            The updated gateway account.

        Raises:
            ValidationException: Credential encryption is unavailable.
            NotFoundException: The gateway does not exist.
        """
        gateway = await self.gateways.get_by_id(id)
        GatewayValidator.ipn_secret(
            gateway.kind,
            supplied=data.ipn_secret is not None,
            loc=["ipn_secret"],
        )
        config = self.codec.seal(data)
        if config is None:
            raise ValidationException(
                message="Gateway credential encryption is unavailable.",
                message_code="crypto_encryption_unavailable",
                loc=["config"],
            )
        await self.configs.replace(gateway, config)
        return gateway
