"""Bind crypto gateway storage and services to their native scopes."""

from dishka import Provider, Scope, provide
from papilio.infra.redis.client import RedisClient

from src.apps.finance.crypto.gateways.domain.enums.kind import GatewayKind
from src.apps.finance.crypto.gateways.domain.models.db import ConfigModel
from src.settings.config import CoreSettings
from src.shared.infra.redis.store import ConfigCache

from .app.interfaces.configs import (
    IConfigService,
    IGatewayConfigCache,
    IGatewayConfigCodec,
    IGatewayCredentialService,
)
from .app.interfaces.repositories import (
    IConfigRepository,
    IGatewayFilterReader,
    IGatewayRepository,
)
from .app.interfaces.services import IGatewayService
from .app.services.configs import (
    ConfigService,
    GatewayConfigReaderService,
    ReplaceGatewayConfigService,
)
from .app.services.create import CreateGatewayService
from .app.services.credentials import GatewayCredentialService
from .app.services.crud import GatewayService
from .app.services.search import GatewaySearchService
from .infra.crypto.codec import GatewayConfigCodec
from .infra.pg.repositories.configs import ConfigRepository
from .infra.pg.repositories.crud import GatewayRepository
from .infra.pg.repositories.options import GatewayFilterReader


class GatewaysProvider(Provider):
    scope = Scope.REQUEST

    repo = provide(GatewayRepository, provides=IGatewayRepository)
    config_repo = provide(ConfigRepository, provides=IConfigRepository)
    filters = provide(GatewayFilterReader, provides=IGatewayFilterReader)

    gateways = provide(GatewayService, provides=IGatewayService)
    config_records = provide(ConfigService, provides=IConfigService)
    credentials = provide(
        GatewayCredentialService, provides=IGatewayCredentialService
    )
    search = provide(GatewaySearchService)
    create = provide(CreateGatewayService)
    config_reader = provide(GatewayConfigReaderService)
    replace_config = provide(ReplaceGatewayConfigService)

    @provide(scope=Scope.APP)
    def cache(self, redis: RedisClient | None) -> IGatewayConfigCache:
        """Bind the provider-kind cache for encrypted configuration."""
        cache = ConfigCache[GatewayKind, ConfigModel](
            redis, "finance:crypto:configs:v1", ConfigModel
        )
        return cache

    @provide(scope=Scope.APP)
    def codec(self, settings: CoreSettings) -> IGatewayConfigCodec:
        """Bind credential encryption to the existing deployment key."""
        return GatewayConfigCodec(settings.crypto)
