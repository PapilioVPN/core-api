"""Bind Plisio invoice issuance to its native HTTP and SQL scopes."""

from collections.abc import Iterator
from logging import Filter, LogRecord, getLogger

from dishka import Provider, Scope, provide
from papilio.infra.http.connection import HTTPConnection

from .app.interfaces.invoice import IPlisioClient, IPlisioInvoiceService
from .app.pipelines.invoice import PlisioInvoicePipeline
from .infra.client import PlisioClient


class _CredentialFilter(Filter):
    def filter(self, record: LogRecord) -> bool:
        return PlisioClient.__base_url__ not in record.getMessage()


class PlisioProvider(Provider):
    scope = Scope.APP

    invoices = provide(PlisioInvoicePipeline, provides=IPlisioInvoiceService)

    @provide
    def client(self, connection: HTTPConnection) -> Iterator[IPlisioClient]:
        """Bind the client and suppress request URLs carrying the API key."""
        logger = getLogger("httpx")
        credentials = _CredentialFilter()
        logger.addFilter(credentials)
        try:
            yield PlisioClient(connection)
        finally:
            logger.removeFilter(credentials)
