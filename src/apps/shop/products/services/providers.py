"""Bind shop service operations to the native request scope."""

from dishka import Provider, Scope, provide

from src.apps.shop.products.services.app.interfaces.public import (
    IPublicServiceSearchService,
)
from src.apps.shop.products.services.app.interfaces.repositories import (
    IPublicServiceReader,
    IServiceRepository,
)
from src.apps.shop.products.services.app.interfaces.services import (
    IShopService,
)
from src.apps.shop.products.services.app.services.crud import ShopService
from src.apps.shop.products.services.app.services.public import (
    PublicServiceSearchService,
)
from src.apps.shop.products.services.infra.pg.repositories.crud import (
    ServiceRepository,
)
from src.apps.shop.products.services.infra.pg.repositories.public import (
    PublicServiceReader,
)


class ServicesProvider(Provider):
    scope = Scope.REQUEST

    repo = provide(ServiceRepository, provides=IServiceRepository)
    services = provide(ShopService, provides=IShopService)
    public_reader = provide(PublicServiceReader, provides=IPublicServiceReader)
    public = provide(
        PublicServiceSearchService, provides=IPublicServiceSearchService
    )
