"""Bind hosted payment requests and provider adapters."""

from dishka import AnyOf, Provider, Scope, provide

from .app.interfaces.confirm import IConfirmPaymentService
from .app.interfaces.link import (
    ICreateLinkService,
    IVarizaClient,
)
from .app.interfaces.repositories import (
    IDeliveryRepository,
    IPaymentRepository,
)
from .app.interfaces.services import IDeliveryService, IPaymentService
from .app.interfaces.webhook import IVarizaWebhookCodec, IVarizaWebhookService
from .app.pipelines.link import LinkPipeline
from .app.services.confirm import ConfirmPaymentService
from .app.services.crud import PaymentService
from .app.services.deliveries import DeliveryService
from .app.services.webhook import VarizaWebhookService
from .infra.pg.repositories.crud import PaymentRepository
from .infra.pg.repositories.deliveries import DeliveryRepository
from .infra.variza.client import VarizaClient
from .infra.variza.webhook import VarizaWebhookCodec


class PaymentsProvider(Provider):
    scope = Scope.REQUEST

    repo = provide(
        PaymentRepository,
        provides=AnyOf[PaymentRepository, IPaymentRepository],
    )
    delivery_repo = provide(DeliveryRepository, provides=IDeliveryRepository)
    payments = provide(PaymentService, provides=IPaymentService)
    deliveries = provide(DeliveryService, provides=IDeliveryService)
    webhook_codec = provide(
        VarizaWebhookCodec, provides=IVarizaWebhookCodec, scope=Scope.APP
    )
    webhook = provide(VarizaWebhookService, provides=IVarizaWebhookService)
    confirm = provide(ConfirmPaymentService, provides=IConfirmPaymentService)
    variza = provide(VarizaClient, provides=IVarizaClient, scope=Scope.APP)
    create_link = provide(
        LinkPipeline, provides=ICreateLinkService, scope=Scope.APP
    )
