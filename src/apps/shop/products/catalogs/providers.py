"""Bind catalog services, commands, queries and cache."""

from dishka import Provider, Scope, provide

from src.apps.shop.products.catalogs.app.interfaces.cache import ICatalogCache
from src.apps.shop.products.catalogs.app.interfaces.edit import (
    ICatalogCreateService,
    ICatalogUpdateService,
)
from src.apps.shop.products.catalogs.app.interfaces.public import (
    IPublicCatalogReaderService,
    IServiceCatalogSearchService,
)
from src.apps.shop.products.catalogs.app.interfaces.reads import (
    ICatalogFormService,
    ICatalogReaderService,
    ICatalogSearchService,
)
from src.apps.shop.products.catalogs.app.interfaces.services import (
    ICatalogService,
    ICatalogTermsService,
)
from src.apps.shop.products.catalogs.app.services.by_service import (
    ServiceCatalogSearchService,
)
from src.apps.shop.products.catalogs.app.services.crud import CatalogService
from src.apps.shop.products.catalogs.app.services.edit import (
    CatalogCreateService,
    CatalogUpdateService,
)
from src.apps.shop.products.catalogs.app.services.form import (
    CatalogFormService,
)
from src.apps.shop.products.catalogs.app.services.public import (
    PublicCatalogReaderService,
)
from src.apps.shop.products.catalogs.app.services.reader import (
    CatalogReaderService,
)
from src.apps.shop.products.catalogs.app.services.search import (
    CatalogSearchService,
)
from src.apps.shop.products.catalogs.infra.pg.repositories.crud import (
    CatalogRepository,
)
from src.apps.shop.products.catalogs.infra.pg.repositories.details import (
    CatalogReader,
)
from src.apps.shop.products.catalogs.infra.pg.repositories.public import (
    PublicCatalogReader,
)
from src.apps.shop.products.catalogs.infra.pg.repositories.search import (
    CatalogSearchReader,
)
from src.apps.shop.products.catalogs.infra.pg.repositories.service import (
    ServiceCatalogReader,
)
from src.apps.shop.products.catalogs.infra.redis.store import (
    CatalogCache,
)

from .app.services.terms import CatalogTermsService


class CatalogProvider(Provider):
    scope = Scope.REQUEST

    repo = provide(CatalogRepository)
    reader = provide(CatalogReader)
    search_reader = provide(CatalogSearchReader)
    cache = provide(CatalogCache, scope=Scope.APP, provides=ICatalogCache)
    catalogs = provide(CatalogService, provides=ICatalogService)
    terms = provide(CatalogTermsService, provides=ICatalogTermsService)
    create_command = provide(
        CatalogCreateService, provides=ICatalogCreateService
    )
    update_command = provide(
        CatalogUpdateService, provides=ICatalogUpdateService
    )
    query = provide(CatalogReaderService, provides=ICatalogReaderService)
    search = provide(CatalogSearchService, provides=ICatalogSearchService)
    form = provide(CatalogFormService, provides=ICatalogFormService)
    public_reader = provide(PublicCatalogReader)
    public = provide(
        PublicCatalogReaderService, provides=IPublicCatalogReaderService
    )
    service_reader = provide(ServiceCatalogReader)
    service = provide(
        ServiceCatalogSearchService, provides=IServiceCatalogSearchService
    )
