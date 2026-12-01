"""Bind payment persistence and hosted invoice issuance."""

from collections.abc import Iterator
from logging import Filter, LogRecord, getLogger

from dishka import Provider, Scope, provide
from papilio.infra.http.connection import HTTPConnection

from .app.interfaces.nowpayments import (
    INowPaymentsClient,
    INowPaymentsInvoiceService,
)
from .app.interfaces.plisio import IPlisioClient, IPlisioInvoiceService
from .app.interfaces.repositories import IPaymentRepository
from .app.interfaces.services import IPaymentService
from .app.pipelines.nowpayments import NowPaymentsInvoicePipeline
from .app.pipelines.plisio import PlisioInvoicePipeline
from .app.services.crud import PaymentService
from .infra.nowpayments.client import NowPaymentsClient
from .infra.pg.repositories.crud import PaymentRepository
from .infra.plisio.client import PlisioClient


class _CredentialFilter(Filter):
    def filter(self, record: LogRecord) -> bool:
        return PlisioClient.__base_url__ not in record.getMessage()


class PaymentsProvider(Provider):
    scope = Scope.REQUEST

    repo = provide(PaymentRepository, provides=IPaymentRepository)
    payments = provide(PaymentService, provides=IPaymentService)

    nowpayments_client = provide(
        NowPaymentsClient, provides=INowPaymentsClient, scope=Scope.APP
    )
    nowpayments = provide(
        NowPaymentsInvoicePipeline,
        provides=INowPaymentsInvoiceService,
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
