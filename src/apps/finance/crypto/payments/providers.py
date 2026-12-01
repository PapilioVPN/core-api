"""Bind native PostgreSQL storage for crypto payments."""

from dishka import Provider, Scope, provide

from .app.interfaces.repositories import IPaymentRepository
from .app.interfaces.services import IPaymentService
from .app.services.crud import PaymentService
from .infra.pg.repositories.crud import PaymentRepository


class PaymentsProvider(Provider):
    scope = Scope.REQUEST

    repo = provide(PaymentRepository, provides=IPaymentRepository)
    payments = provide(PaymentService, provides=IPaymentService)
