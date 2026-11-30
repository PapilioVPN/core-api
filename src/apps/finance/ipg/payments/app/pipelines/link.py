"""Run one provider request between committed database phases."""

from dishka import AsyncContainer
from papilio.errors.exceptions import ValidationException
from papilio.infra.db.tools.decorators import transactional
from papilio.infra.scopes import Inject, request_scoped

from src.apps.finance.ipg.gateways.domain.enums.kind import GatewayKind
from src.apps.finance.ipg.payments.domain.dtos.create import PaymentCreate
from src.apps.finance.ipg.payments.domain.models.db import PaymentModel
from src.apps.finance.ipg.payments.domain.models.link import (
    LinkRequest,
    PaymentLink,
    ProviderLink,
)

from ....gateways.app.interfaces.configs import IGatewayConfigService
from ..interfaces.create import IZarinPalClient, IZibalClient
from ..interfaces.services import IPaymentService


class PaymentLinkPipeline:
    def __init__(
        self,
        container: AsyncContainer,
        zarinpal: IZarinPalClient,
        zibal: IZibalClient,
    ) -> None:
        self.container = container
        self.clients = {
            GatewayKind.ZARINPAL: zarinpal,
            GatewayKind.ZIBAL: zibal,
        }

    async def create(self, data: PaymentCreate) -> PaymentLink:
        """Issue one payment link for a trusted calling service.

        Args:
            data: Selected gateway, amount in whole rials and callback URL.

        Returns:
            Payment identity and the committed provider outcome.
        """
        request = await self._prepare(data)
        link = await self.clients[data.kind].create(request)
        result = await self._finish(request.payment_id, link)
        return result

    @request_scoped
    @transactional
    async def _prepare(
        self,
        data: PaymentCreate,
        *,
        configs: IGatewayConfigService = Inject(),
        payments: IPaymentService = Inject(),
    ) -> LinkRequest:
        """Commit one payment before contacting the selected provider.

        Args:
            data: Trusted payment terms in whole rials.
            configs: Authoritative gateway configuration service.
            payments: Scoped payment record service.

        Returns:
            The materialized request to send after committing.

        Raises:
            ValidationException: The provider is inactive or unavailable.
        """
        merchant = await configs.merchant(data.kind)
        if merchant is None:
            raise ValidationException(
                message="The selected gateway is unavailable.",
                message_code="ipg_gateway_unavailable",
                loc=["kind"],
            )
        payment = await payments.create(
            PaymentModel(
                gateway_id=merchant.gateway_id,
                amount=data.amount,
                description=data.description,
                credential=merchant.token,
            )
        )
        return LinkRequest(
            payment.id,
            merchant.id,
            data.amount,
            data.description,
            str(data.callback_url),
        )

    @request_scoped
    @transactional
    async def _finish(
        self,
        id: int,
        link: ProviderLink,
        *,
        payments: IPaymentService = Inject(),
    ) -> PaymentLink:
        """Commit the observed outcome and return it to the caller.

        Args:
            id: Payment identity committed before dispatch.
            link: Observed provider response or classified failure.
            payments: Scoped payment record service.

        Returns:
            The stored issuance status and redirect URL if issued.
        """
        payment = await payments.save_link(id, link)
        result = PaymentLink(
            payment.id, payment.status, payment.pay_url, payment.reference
        )
        return result
