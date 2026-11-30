"""Run the link creation command between committed SQL phases."""

from dishka import AsyncContainer
from papilio.infra.db.tools.decorators import transactional
from papilio.infra.scopes import Inject, request_scoped
from papilio.utils.dates import utc_now
from pydantic import HttpUrl

from src.apps.finance.card_gateway.payments.domain.enums.failure import (
    LinkFailure,
)
from src.apps.finance.card_gateway.payments.domain.models.link import (
    Link,
    LinkPreparation,
    LinkRequest,
    LinkResult,
)

from ....gateways.app.interfaces.configs import IGatewayConfigService
from ..interfaces.link import IVarizaClient
from ..interfaces.repositories import (
    IPaymentRepository,
)


class LinkPipeline:
    def __init__(
        self, container: AsyncContainer, variza: IVarizaClient
    ) -> None:
        self.container = container
        self.variza = variza

    async def create(self, id: int, return_url: HttpUrl) -> LinkResult:
        """Issue or reuse a link for a payment already committed by the caller.

        Args:
            id: Identity of the payment holding the trusted rial amount.
            return_url: Trusted HTTPS destination after Variza redirects the
                buyer. The caller starts this operation outside its SQL work.

        Returns:
            A persisted link or the typed outcome of the attempt.
        """
        prepared = await self._prepare(id)
        result = prepared.result
        if prepared.request is not None:
            result = await self.variza.create(prepared.request, return_url)
            if result.failure is not LinkFailure.UNKNOWN:
                result = await self._finish(id, result)
        return result

    @request_scoped
    @transactional
    async def _prepare(
        self,
        id: int,
        *,
        payments: IPaymentRepository = Inject(),
        configs: IGatewayConfigService = Inject(),
    ) -> LinkPreparation:
        """Read a valid existing link or claim a new outbound attempt.

        Args:
            id: Committed payment identity.
            payments: Request-scoped payment repository.
            configs: Authoritative link settings.

        Returns:
            The current result and dispatch terms in rials when this
            operation owns a new attempt.
        """
        payment = await payments.get_by_id(id)
        now = utc_now()
        request = None
        if payment is None:
            result = LinkResult(failure=LinkFailure.NOT_FOUND)
        elif payment.slug is not None and payment.pay_url is not None:
            if payment.expires_at is not None and payment.expires_at <= now:
                result = LinkResult(failure=LinkFailure.EXPIRED)
            else:
                result = LinkResult(
                    link=Link(
                        payment.slug, payment.pay_url, payment.expires_at
                    )
                )
        elif payment.link_requested_at is not None:
            result = LinkResult(failure=LinkFailure.UNKNOWN)
        else:
            config = await configs.link(payment.gateway_id)
            if config is None:
                result = LinkResult(failure=LinkFailure.GATEWAY_UNAVAILABLE)
            else:
                claimed = await payments.claim_link(id, requested_at=now)
                result = LinkResult(failure=LinkFailure.UNKNOWN)
                if claimed is not None:
                    request = LinkRequest(claimed.amount, config)
        return LinkPreparation(result=result, request=request)

    @request_scoped
    @transactional
    async def _finish(
        self,
        id: int,
        result: LinkResult,
        *,
        payments: IPaymentRepository = Inject(),
    ) -> LinkResult:
        """Persist a confirmed link or release a definitively failed claim.

        Args:
            id: Payment identity with a committed dispatch claim.
            result: Typed provider outcome of this attempt.
            payments: Request-scoped payment repository.

        Returns:
            The committed link or the applicable failure.
        """
        link = result.link
        if link is not None:
            payment = await payments.save_link(
                id,
                slug=link.slug,
                pay_url=link.pay_url,
                expires_at=link.expires_at,
            )
            if payment is None:
                result = LinkResult(failure=LinkFailure.UNKNOWN)
        elif result.failure is not LinkFailure.UNKNOWN:
            released = await payments.release_link(id)
            if released is None:
                result = LinkResult(failure=LinkFailure.UNKNOWN)
        return result
