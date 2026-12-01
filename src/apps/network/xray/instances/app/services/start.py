"""Admit and read the operator's tracked Start requests."""

from papilio.errors.exceptions import ConflictException, ValidationException
from papilio.infra.db.tools.decorators import transactional
from papilio.tools.checks import IDChecks
from papilio.utils.dates import utc_now
from papilio_tasks.apps.outbox import OutboxWriter

from src.apps.network.nodes.registry.app.services.crud import NodeService

from ...domain.dtos.start import StartRequest
from ...domain.enums.start import StartReason, StartState
from ...domain.models.db import XrayStartOperationModel
from ...domain.models.events import StartRequested
from ...infra.broker.publishers import start_requested
from ..interfaces.repositories import IStartRepository


class StartService(IDChecks[XrayStartOperationModel]):
    entity = "Xray Start operation"

    def __init__(
        self, repo: IStartRepository, nodes: NodeService, outbox: OutboxWriter
    ) -> None:
        self.repo = repo
        self.nodes = nodes
        self.outbox = outbox

    @transactional
    async def request(
        self, node_id: int, instance_id: str, data: StartRequest
    ) -> XrayStartOperationModel:
        """Commit a new request and its event, or return an existing request.

        Args:
            node_id: Registered management endpoint.
            instance_id: Exact Xray instance name configured on that Node.
            data: Stable request key supplied by the panel for retries.

        Returns:
            The admitted or replayed operation.

        Raises:
            NotFoundException: The registered node is absent.
            ValidationException: The node cannot accept a new request.
            ConflictException: Another request already owns this instance.
        """
        operation = await self.repo.find_request(
            node_id, instance_id, data.request_key
        )
        if operation is None:
            node = await self.nodes.get_by_id(node_id)
            if not node.is_enabled:
                raise ValidationException(
                    message="Enable this node before starting Xray.",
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
                XrayStartOperationModel(
                    node_id=node_id,
                    instance_id=instance_id,
                    request_key=data.request_key,
                    connection_revision=node.connection_revision,
                )
            )
            if operation is None:
                operation = await self.repo.find_request(
                    node_id, instance_id, data.request_key
                )
                if operation is None:
                    raise ConflictException(
                        message="An Xray Start is already active.",
                        message_code="xray_start_active",
                        unique_dict={},
                    )
            else:
                await self.outbox.append(
                    start_requested, StartRequested(operation_id=operation.id)
                )
        return self._observed(operation)

    async def get(
        self, node_id: int, instance_id: str, id: int
    ) -> XrayStartOperationModel:
        """Read one operation under its registered Node and Xray instance."""
        operation = await self.repo.find_operation(node_id, instance_id, id)
        record = self._check_for_id_existence(id, operation)
        return self._observed(record)

    @staticmethod
    def _observed(
        operation: XrayStartOperationModel,
    ) -> XrayStartOperationModel:
        if (
            operation.state is StartState.RUNNING
            and operation.deadline_at is not None
            and operation.deadline_at <= utc_now()
        ):
            operation = operation.model_copy(
                update={
                    "state": StartState.UNKNOWN,
                    "reason": StartReason.EXPIRED,
                    "finished_at": operation.deadline_at,
                }
            )
        return operation
