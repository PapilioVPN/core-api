"""Admit and read an operator's Xray instance operations."""

from papilio.errors.exceptions import ConflictException, ValidationException
from papilio.infra.db.tools.decorators import transactional
from papilio.tools.checks import IDChecks
from papilio.utils.dates import utc_now
from papilio_tasks.apps.outbox import OutboxWriter

from src.apps.network.nodes.registry.app.services.crud import NodeService

from ...domain.dtos.operations import OperationRequest
from ...domain.enums.operations import (
    OperationAction,
    OperationReason,
    OperationState,
)
from ...domain.models.db import XrayOperationModel
from ...domain.models.events import OperationRequested
from ...infra.broker.publishers import start_requested, stop_requested
from ..interfaces.repositories import IOperationRepository

PUBLICATIONS = {
    OperationAction.START: start_requested,
    OperationAction.STOP: stop_requested,
}


class OperationService(IDChecks[XrayOperationModel]):
    entity = "Xray operation"

    def __init__(
        self,
        repo: IOperationRepository,
        nodes: NodeService,
        outbox: OutboxWriter,
    ) -> None:
        self.repo = repo
        self.nodes = nodes
        self.outbox = outbox

    @transactional
    async def request(
        self,
        node_id: int,
        instance_id: str,
        data: OperationRequest,
        *,
        action: OperationAction,
    ) -> XrayOperationModel:
        """Commit a new request and its event, or return an existing request.

        Args:
            node_id: Registered management endpoint.
            instance_id: Exact Xray instance name configured on that Node.
            data: Stable request key supplied by the panel for retries.
            action: Operation selected by the authenticated entrypoint.

        Returns:
            The admitted or replayed operation.

        Raises:
            NotFoundException: The registered node is absent.
            ValidationException: The node cannot accept a new request.
            ConflictException: An operation is active or the action conflicts.
        """
        operation = await self.repo.find_request(
            node_id, instance_id, data.request_key
        )
        if operation is None:
            node = await self.nodes.get_by_id(node_id)
            if not node.is_enabled:
                raise ValidationException(
                    message="Enable this node before managing Xray.",
                    message_code="node_disabled",
                    loc=["node_id"],
                )
            if node.api_key_ciphertext is None:
                raise ValidationException(
                    message="Configure a usable Node API key.",
                    message_code="node_key_unavailable",
                    loc=["node_id"],
                )
            await self.repo.expire(node_id, instance_id, utc_now())
            operation = await self.repo.admit(
                XrayOperationModel(
                    node_id=node_id,
                    instance_id=instance_id,
                    request_key=data.request_key,
                    connection_revision=node.connection_revision,
                    action=action,
                )
            )
            if operation is None:
                operation = await self.repo.find_request(
                    node_id, instance_id, data.request_key
                )
                if operation is None:
                    raise ConflictException(
                        message="An Xray operation is already active.",
                        message_code=f"xray_{action.value}_active",
                        unique_dict={},
                    )
            else:
                await self.outbox.append(
                    PUBLICATIONS[action],
                    OperationRequested(operation_id=operation.id),
                )
        if operation.action is not action:
            raise ConflictException(
                message="This request key belongs to another Xray action.",
                message_code="xray_operation_key_conflict",
                unique_dict={},
            )
        return self._observed(operation)

    async def get(
        self,
        node_id: int,
        instance_id: str,
        id: int,
        *,
        action: OperationAction,
    ) -> XrayOperationModel:
        """Read one operation under its registered Node and Xray instance."""
        operation = await self.repo.find_operation(
            node_id, instance_id, id, action
        )
        record = self._check_for_id_existence(id, operation)
        return self._observed(record)

    @staticmethod
    def _observed(
        operation: XrayOperationModel,
    ) -> XrayOperationModel:
        if (
            operation.state is OperationState.RUNNING
            and operation.deadline_at is not None
            and operation.deadline_at <= utc_now()
        ):
            operation = operation.model_copy(
                update={
                    "state": OperationState.UNKNOWN,
                    "reason": (
                        OperationReason.STOP_EXPIRED
                        if operation.action is OperationAction.STOP
                        else OperationReason.START_EXPIRED
                    ),
                    "finished_at": operation.deadline_at,
                }
            )
        return operation
