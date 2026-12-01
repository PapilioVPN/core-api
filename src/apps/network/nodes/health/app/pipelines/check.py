"""Read the target, run one RPC and persist the current observation."""

from dishka import AsyncContainer
from papilio.errors.exceptions import ConflictException, ValidationException
from papilio.infra.db.tools.decorators import transactional
from papilio.infra.scopes import Inject, request_scoped
from papilio.tools.checks import IDChecks

from ...domain.enums.status import HealthStatus
from ...domain.models.check import HealthTarget, NodeHealth
from ..interfaces.gateway import IHealthGateway
from ..interfaces.repositories import IHealthRepository


class HealthPipeline(IDChecks[HealthTarget]):
    entity = "Node"

    def __init__(
        self, container: AsyncContainer, gateway: IHealthGateway
    ) -> None:
        self.container = container
        self.gateway = gateway

    async def check(self, id: int) -> NodeHealth:
        """Check the target outside PostgreSQL and return the stored result."""
        target = await self._target(id)
        status = await self.gateway.check(target)
        if status is None:
            raise ValidationException(
                message="Configure a usable Node API key.",
                message_code="node_key_unavailable",
                loc=["api_key"],
            )
        return await self._record(target, status)

    @request_scoped
    async def _target(
        self, id: int, *, repo: IHealthRepository = Inject()
    ) -> HealthTarget:
        target = self._check_for_id_existence(id, await repo.find_target(id))
        if not target.is_enabled:
            raise ValidationException(
                message="Enable this node before checking its health.",
                message_code="node_disabled",
                loc=["is_enabled"],
            )
        return target

    @request_scoped
    @transactional
    async def _record(
        self,
        target: HealthTarget,
        status: HealthStatus,
        *,
        repo: IHealthRepository = Inject(),
    ) -> NodeHealth:
        health = await repo.record(target, status)
        if health is None:
            raise ConflictException(
                message="This check is no longer current.",
                message_code="node_health_superseded",
                unique_dict={},
            )
        return health
