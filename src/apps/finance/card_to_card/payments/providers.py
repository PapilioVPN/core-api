"""Bind card payment storage, commands and receipt upload."""

from dishka import AnyOf, Provider, Scope, provide

from .app.interfaces.repositories import (
    ICardPaymentFilterReader,
    ICardPaymentRepository,
)
from .app.interfaces.search import ICardPaymentSearchService
from .app.interfaces.services import ICardPaymentService
from .app.interfaces.uploads import IReceiptUpload
from .app.interfaces.writes import (
    IAutoPaymentService,
    IConfirmTransferService,
    IManualPaymentService,
    IReviewPaymentService,
)
from .app.services.auto import AutoPaymentService
from .app.services.auto_confirm import ConfirmTransferService
from .app.services.crud import CardPaymentService
from .app.services.manual import ManualPaymentService
from .app.services.manual_confirm import ReviewPaymentService
from .app.services.search import CardPaymentSearchService
from .app.services.uploads import ReceiptUploadService
from .infra.pg.repositories.crud import CardPaymentRepository
from .infra.pg.repositories.filters import CardPaymentFilterReader


class CardPaymentProvider(Provider):
    scope = Scope.REQUEST

    repo = provide(
        CardPaymentRepository,
        provides=AnyOf[CardPaymentRepository, ICardPaymentRepository],
    )
    filters = provide(
        CardPaymentFilterReader, provides=ICardPaymentFilterReader
    )
    service = provide(CardPaymentService, provides=ICardPaymentService)
    query = provide(
        CardPaymentSearchService, provides=ICardPaymentSearchService
    )
    auto = provide(AutoPaymentService, provides=IAutoPaymentService)
    manual = provide(ManualPaymentService, provides=IManualPaymentService)
    confirm = provide(ConfirmTransferService, provides=IConfirmTransferService)
    review = provide(ReviewPaymentService, provides=IReviewPaymentService)
    upload = provide(
        ReceiptUploadService, provides=IReceiptUpload, scope=Scope.APP
    )
