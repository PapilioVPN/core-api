"""Bind payment persistence and hosted invoice issuance."""

from collections.abc import Iterator
from logging import Filter, LogRecord, getLogger

from dishka import Provider, Scope, provide
from papilio.infra.http.connection import HTTPConnection

from .app.interfaces.confirm import IConfirmPaymentService
from .app.interfaces.nowpayments import (
    INowPaymentsClient,
    INowPaymentsInvoiceService,
    INowPaymentsVerifyService,
    IVerificationRequestService,
)
from .app.interfaces.plisio import IPlisioClient, IPlisioInvoiceService
from .app.interfaces.repositories import (
    IPaymentFilterReader,
    IPaymentRepository,
    IPaymentSearchReader,
    IVerifyRepository,
)
from .app.interfaces.search import IPaymentSearchService
from .app.interfaces.services import IPaymentService
from .app.interfaces.webhook import (
    INowPaymentsWebhookCodec,
    INowPaymentsWebhookService,
    IPlisioWebhookCodec,
    IPlisioWebhookService,
)
from .app.pipelines.nowpayments import (
    NowPaymentsInvoicePipeline,
    NowPaymentsVerifyPipeline,
)
from .app.pipelines.plisio import PlisioInvoicePipeline
from .app.pipelines.verify import VerifyPipeline
from .app.services.confirm import ConfirmPaymentService
from .app.services.crud import PaymentService
from .app.services.search import PaymentSearchService
from .app.services.verification import VerificationRequestService
from .app.services.webhook import (
    NowPaymentsWebhookService,
    PlisioWebhookService,
)
from .infra.nowpayments.client import NowPaymentsClient
from .infra.nowpayments.webhook import NowPaymentsWebhookCodec
from .infra.pg.repositories.crud import PaymentRepository
from .infra.pg.repositories.filters import PaymentFilterReader
from .infra.pg.repositories.search import PaymentSearchReader
from .infra.pg.repositories.verify import VerifyRepository
from .infra.plisio.client import PlisioClient
from .infra.plisio.webhook import PlisioWebhookCodec


class _CredentialFilter(Filter):
    def filter(self, record: LogRecord) -> bool:
        return PlisioClient.__base_url__ not in record.getMessage()


class PaymentsProvider(Provider):
    scope = Scope.REQUEST

    repo = provide(PaymentRepository, provides=IPaymentRepository)
    checks = provide(VerifyRepository, provides=IVerifyRepository)
    verify = provide(VerifyPipeline, scope=Scope.APP)
    payments = provide(PaymentService, provides=IPaymentService)
    search_reader = provide(PaymentSearchReader, provides=IPaymentSearchReader)
    filters = provide(PaymentFilterReader, provides=IPaymentFilterReader)
    search = provide(PaymentSearchService, provides=IPaymentSearchService)
    confirm = provide(ConfirmPaymentService, provides=IConfirmPaymentService)
    verification = provide(
        VerificationRequestService, provides=IVerificationRequestService
    )
    nowpayments_hook = provide(
        NowPaymentsWebhookService, provides=INowPaymentsWebhookService
    )
    nowpayments_codec = provide(
        NowPaymentsWebhookCodec,
        provides=INowPaymentsWebhookCodec,
        scope=Scope.APP,
    )

    plisio_hook = provide(PlisioWebhookService, provides=IPlisioWebhookService)
    plisio_codec = provide(
        PlisioWebhookCodec, provides=IPlisioWebhookCodec, scope=Scope.APP
    )

    nowpayments_client = provide(
        NowPaymentsClient, provides=INowPaymentsClient, scope=Scope.APP
    )
    nowpayments = provide(
        NowPaymentsInvoicePipeline,
        provides=INowPaymentsInvoiceService,
        scope=Scope.APP,
    )
    nowpayments_verify = provide(
        NowPaymentsVerifyPipeline,
        provides=INowPaymentsVerifyService,
        scope=Scope.APP,
    )
    plisio = provide(
        PlisioInvoicePipeline, provides=IPlisioInvoiceService, scope=Scope.APP
    )

    @provide(scope=Scope.APP)
    def plisio_client(
        self, connection: HTTPConnection
    ) -> Iterator[IPlisioClient]:
        """Bind the client and suppress request URLs carrying the API key."""
        logger = getLogger("httpx")
        credentials = _CredentialFilter()
        logger.addFilter(credentials)
        try:
            yield PlisioClient(connection)
        finally:
            logger.removeFilter(credentials)
