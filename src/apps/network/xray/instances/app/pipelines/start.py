"""Dispatch a committed Xray Start outside the SQL phases."""

from datetime import timedelta

from dishka import AsyncContainer
from papilio.infra.db.tools.decorators import transactional
from papilio.infra.scopes import Inject, request_scoped
from papilio.utils.dates import utc_now

from src.apps.network.nodes.registry.app.services.crud import NodeService

from ...domain.enums.start import StartReason, StartState
from ...domain.models.db import XrayStartOperationModel
from ...domain.models.start import StartAttempt, StartOutcome
from ..interfaces.gateway import IXrayGateway
from ..interfaces.repositories import IStartRepository

CLAIM_WINDOW = timedelta(minutes=1)


class StartPipeline:
    def __init__(
        self, container: AsyncContainer, gateway: IXrayGateway
    ) -> None:
        self.container = container
        self.gateway = gateway

    async def run(self, id: int) -> XrayStartOperationModel | None:
        """Dispatch the operation once and persist its observed result.

        Args:
            id: Durable operation identity from the committed event.

        Returns:
            The stored result, or None when this event owns no completion.
        """
        attempt = await self._claim(id)
        operation = None
        if attempt is not None:
            node = attempt.node
            target = attempt.operation
            if (
                not node.is_enabled
                or node.connection_revision != target.connection_revision
            ):
                outcome = StartOutcome(
                    StartState.REJECTED, StartReason.NODE_CHANGED
                )
            else:
                outcome = await self.gateway.start(node, target.instance_id)
            operation = await self._finish(id, outcome)
        return operation

    @request_scoped
    @transactional
    async def _claim(
        self,
        id: int,
        *,
        repo: IStartRepository = Inject(),
        nodes: NodeService = Inject(),
    ) -> StartAttempt | None:
        now = utc_now()
        operation = await repo.claim(id, now=now, deadline=now + CLAIM_WINDOW)
        attempt = None
        if operation is not None:
            node = await nodes.get_by_id(operation.node_id)
            attempt = StartAttempt(operation, node)
        return attempt

    @request_scoped
    @transactional
    async def _finish(
        self,
        id: int,
        outcome: StartOutcome,
        *,
        repo: IStartRepository = Inject(),
    ) -> XrayStartOperationModel | None:
        stored = await repo.finish(id, outcome, now=utc_now())
        return stored
