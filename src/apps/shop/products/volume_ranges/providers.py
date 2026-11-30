"""Bind range CRUD, configuration, and public queries."""

from dishka import Provider, Scope, provide

from src.apps.shop.products.volume_ranges.app.interfaces.edit import (
    IRangeCreateService,
    IRangeReplaceService,
)
from src.apps.shop.products.volume_ranges.app.interfaces.reads import (
    IPublicRangeReaderService,
    IQuoteService,
)
from src.apps.shop.products.volume_ranges.app.interfaces.repositories import (
    IPublicRangeReader,
    IQuoteReader,
    IVolumeRangeRepository,
)
from src.apps.shop.products.volume_ranges.app.interfaces.services import (
    IVolumeRangeService,
)
from src.apps.shop.products.volume_ranges.app.services.crud import (
    VolumeRangeService,
)
from src.apps.shop.products.volume_ranges.app.services.edit import (
    RangeCreateService,
    RangeReplaceService,
)
from src.apps.shop.products.volume_ranges.app.services.public import (
    PublicRangeReaderService,
)
from src.apps.shop.products.volume_ranges.app.services.quote import (
    QuoteService,
)
from src.apps.shop.products.volume_ranges.infra.pg.repositories.crud import (
    VolumeRangeRepository,
)
from src.apps.shop.products.volume_ranges.infra.pg.repositories.public import (
    PublicRangeReader,
)
from src.apps.shop.products.volume_ranges.infra.pg.repositories.quote import (
    QuoteReader,
)


class RangeProvider(Provider):
    scope = Scope.REQUEST

    repo = provide(VolumeRangeRepository, provides=IVolumeRangeRepository)
    service = provide(VolumeRangeService, provides=IVolumeRangeService)
    create_command = provide(RangeCreateService, provides=IRangeCreateService)
    replace_command = provide(
        RangeReplaceService, provides=IRangeReplaceService
    )
    public_reader = provide(PublicRangeReader, provides=IPublicRangeReader)
    public = provide(
        PublicRangeReaderService, provides=IPublicRangeReaderService
    )
    quote_reader = provide(QuoteReader, provides=IQuoteReader)
    quote = provide(QuoteService, provides=IQuoteService)
