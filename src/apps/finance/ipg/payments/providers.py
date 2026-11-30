"""Bind IPG persistence, verification and the async payment SDK."""

from dishka import AnyOf, Provider, Scope, provide

from src.apps.finance.ipg.payments.app.interfaces.repositories import (
    IPaymentRepository,
    IVerifyRepository,
)

from .app.interfaces.callback import ICallbackVerificationService
from .app.interfaces.create import (
    ICreatePaymentService,
    IZarinPalClient,
    IZibalClient,
)
from .app.interfaces.services import IPaymentService
from .app.pipelines.link import PaymentLinkPipeline
from .app.pipelines.verify import VerifyPipeline
from .app.services.callback import CallbackVerificationService
from .app.services.crud import PaymentService
from .app.services.reconcile import ReconciliationService
from .infra.pg.repositories.crud import PaymentRepository
from .infra.pg.repositories.verify import VerifyRepository
from .infra.zarinpal.client import ZarinPalClient
from .infra.zibal.client import ZibalClient


class PaymentsProvider(Provider):
    scope = Scope.REQUEST

    repo = provide(
        PaymentRepository,
        provides=AnyOf[PaymentRepository, IPaymentRepository],
    )
    checks = provide(VerifyRepository, provides=IVerifyRepository)
    reconciliation = provide(ReconciliationService, scope=Scope.APP)
    verify = provide(VerifyPipeline, scope=Scope.APP)
    callback = provide(
        CallbackVerificationService,
        provides=ICallbackVerificationService,
        scope=Scope.APP,
    )
    payments = provide(PaymentService, provides=IPaymentService)
    zarinpal = provide(
        ZarinPalClient, provides=IZarinPalClient, scope=Scope.APP
    )
    zibal = provide(ZibalClient, provides=IZibalClient, scope=Scope.APP)
    create = provide(
        PaymentLinkPipeline, provides=ICreatePaymentService, scope=Scope.APP
    )
