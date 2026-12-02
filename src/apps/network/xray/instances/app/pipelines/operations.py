"""Dispatch committed Xray operations outside the SQL phases."""

from datetime import timedelta

from dishka import AsyncContainer
from papilio.infra.db.tools.decorators import transactional
from papilio.infra.scopes import Inject, request_scoped
from papilio.utils.dates import utc_now

from src.apps.network.nodes.registry.app.services.crud import NodeService

from ...domain.enums.operations import (
    OperationAction,
    OperationReason,
    OperationState,
)
from ...domain.models.db import XrayOperationModel
from ...domain.models.operations import OperationAttempt, OperationOutcome
from ..interfaces.gateway import IXrayGateway
from ..interfaces.repositories import IOperationRepository

CLAIM_WINDOW = timedelta(minutes=1)


class OperationPipeline:
    def __init__(
        self, container: AsyncContainer, gateway: IXrayGateway
    ) -> None:
        self.container = container
        self.effects = {
            OperationAction.START: gateway.start,
            OperationAction.STOP: gateway.stop,
        }

    async def run(
        self, id: int, action: OperationAction
    ) -> XrayOperationModel | None:
        """Dispatch the operation once and persist its observed result.

        Args:
            id: Durable operation identity from the committed event.
            action: Action assigned to the event's subject.

        Returns:
            The stored result, or None when this event owns no completion.
        """
        attempt = await self._claim(id, action)
        operation = None
        if attempt is not None:
            node = attempt.node
            target = attempt.operation
            if (
                not node.is_enabled
                or node.connection_revision != target.connection_revision
            ):
                outcome = OperationOutcome(
                    OperationState.REJECTED, OperationReason.NODE_CHANGED
                )
            else:
                outcome = await self.effects[action](node, target.instance_id)
            operation = await self._finish(id, outcome)
        return operation

    @request_scoped
    @transactional
    async def _claim(
        self,
        id: int,
        action: OperationAction,
        *,
        repo: IOperationRepository = Inject(),
        nodes: NodeService = Inject(),
    ) -> OperationAttempt | None:
        now = utc_now()
        operation = await repo.claim(
            id, action, now=now, deadline=now + CLAIM_WINDOW
        )
        attempt = None
        if operation is not None:
            node = await nodes.get_by_id(operation.node_id)
            attempt = OperationAttempt(operation, node)
        return attempt

    @request_scoped
    @transactional
    async def _finish(
        self,
        id: int,
        outcome: OperationOutcome,
        *,
        repo: IOperationRepository = Inject(),
    ) -> XrayOperationModel | None:
        stored = await repo.finish(id, outcome, now=utc_now())
        return stored
