"""Bind card gateway administration to the native request scope."""

from dishka import AnyOf, Provider, Scope, provide
from papilio.infra.redis.client import RedisClient

from src.apps.finance.card_gateway.gateways.domain.enums.kind import (
    GatewayKind,
)
from src.apps.finance.card_gateway.gateways.domain.models.db import ConfigModel
from src.settings.config import CoreSettings
from src.shared.infra.redis.store import ConfigCache

from .app.interfaces.cache import IGatewayConfigCache
from .app.interfaces.configs import (
    IConfigService,
    IGatewayConfigCodec,
    IGatewayConfigService,
)
from .app.interfaces.reader import IGatewayConfigReaderService
from .app.interfaces.repositories import (
    IConfigRepository,
    IGatewayRepository,
)
from .app.interfaces.services import IGatewayService
from .app.interfaces.writes import (
    IGatewayCreateService,
    IReplaceGatewayConfigService,
)
from .app.services.configs import ConfigService
from .app.services.create import GatewayCreateService
from .app.services.credentials import GatewayConfigService
from .app.services.crud import GatewayService
from .app.services.reader import GatewayConfigReaderService
from .app.services.replace_config import ReplaceGatewayConfigService
from .infra.crypto.codec import GatewayConfigCodec
from .infra.pg.repositories.configs import ConfigRepository
from .infra.pg.repositories.crud import GatewayRepository


class GatewaysProvider(Provider):
    scope = Scope.REQUEST

    repo = provide(
        GatewayRepository,
        provides=AnyOf[GatewayRepository, IGatewayRepository],
    )
    config_repo = provide(ConfigRepository, provides=IConfigRepository)
    config_records = provide(ConfigService, provides=IConfigService)
    gateways = provide(GatewayService, provides=IGatewayService)
    create = provide(GatewayCreateService, provides=IGatewayCreateService)
    configs = provide(
        ReplaceGatewayConfigService, provides=IReplaceGatewayConfigService
    )

    query = provide(
        GatewayConfigReaderService, provides=IGatewayConfigReaderService
    )
    config_service = provide(
        GatewayConfigService, provides=IGatewayConfigService
    )

    @provide(scope=Scope.APP)
    def cache(self, redis: RedisClient | None) -> IGatewayConfigCache:
        """Bind the provider-kind cache for encrypted configuration."""
        cache = ConfigCache[GatewayKind, ConfigModel](
            redis, "finance:card_gateway:configs:v2", ConfigModel
        )
        return cache

    @provide(scope=Scope.APP)
    def codec(self, settings: CoreSettings) -> IGatewayConfigCodec:
        """Bind credential encryption to the existing deployment key."""
        return GatewayConfigCodec(settings.crypto)
