"""Bind NOWPayments invoice issuance to its native HTTP and SQL scopes."""

from dishka import Provider, Scope, provide

from .app.interfaces.invoice import (
    INowPaymentsClient,
    INowPaymentsInvoiceService,
)
from .app.pipelines.invoice import NowPaymentsInvoicePipeline
from .infra.client import NowPaymentsClient


class NowPaymentsProvider(Provider):
    scope = Scope.APP

    client = provide(NowPaymentsClient, provides=INowPaymentsClient)
    invoices = provide(
        NowPaymentsInvoicePipeline, provides=INowPaymentsInvoiceService
    )
