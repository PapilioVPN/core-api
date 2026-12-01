"""Read the selected hosts outside PostgreSQL and save the complete batch."""

from asyncio import TaskGroup
from collections.abc import Sequence
from datetime import datetime
from decimal import Decimal

from dishka import AsyncContainer
from papilio.infra.db.tools.decorators import transactional
from papilio.infra.scopes import Inject, request_scoped
from papilio.utils.dates import utc_now

from src.apps.network.nodes.info.app.interfaces.gateway import IInfoGateway
from src.apps.network.nodes.info.domain.models.host import InfoResult

from ...domain.dtos.collect import SAMPLE_SECONDS, CollectPolicy
from ...domain.models.collect import StatTarget
from ...domain.models.db import StatModel
from ..helpers.chart import ChartBuilder
from ..interfaces.repositories import IStatsRepository


class CollectPipeline:
    def __init__(
        self, container: AsyncContainer, gateway: IInfoGateway
    ) -> None:
        self.container = container
        self.gateway = gateway

    async def collect(self, policy: CollectPolicy) -> Sequence[StatModel]:
        """Collect at most one scheduled batch for the current UTC slot.

        Args:
            policy: Maximum endpoints in this pass.

        Returns:
            Committed observations, including attempts with missing values.
        """
        bucket = ChartBuilder.bucket(utc_now(), SAMPLE_SECONDS)
        targets = await self._due(bucket, policy.limit)
        async with TaskGroup() as group:
            requests = [
                group.create_task(self.gateway.read(target.node))
                for target in targets
            ]
        rows = [
            self._sample(bucket, target, request.result())
            for target, request in zip(targets, requests, strict=True)
        ]
        stored = await self._save(rows) if rows else ()
        return stored

    @request_scoped
    async def _due(
        self,
        bucket: datetime,
        limit: int,
        *,
        repo: IStatsRepository = Inject(),
    ) -> Sequence[StatTarget]:
        targets = await repo.due(bucket, limit)
        return targets

    @request_scoped
    @transactional
    async def _save(
        self, rows: Sequence[StatModel], *, repo: IStatsRepository = Inject()
    ) -> Sequence[StatModel]:
        stored = await repo.save(rows)
        return stored

    @staticmethod
    def _sample(
        bucket: datetime, target: StatTarget, result: InfoResult
    ) -> StatModel:
        observed = result.info
        cpu = observed.cpu if observed is not None else None
        memory = observed.memory if observed is not None else None
        storage = observed.storage if observed is not None else None
        network = observed.network if observed is not None else None
        return StatModel(
            node_id=target.node.id,
            connection_revision=target.revision,
            bucket_at=bucket,
            received_at=observed.received_at if observed is not None else None,
            status=result.status,
            cpu_percent=cpu.busy_percent if cpu is not None else None,
            memory_used_bytes=(
                Decimal(memory.used_bytes)
                if memory is not None and memory.used_bytes is not None
                else None
            ),
            memory_total_bytes=Decimal(memory.total_bytes)
            if memory is not None
            else None,
            disk_used_bytes=Decimal(storage.used_bytes)
            if storage is not None
            else None,
            disk_total_bytes=Decimal(storage.total_bytes)
            if storage is not None
            else None,
            rx_bytes_per_second=Decimal(network.rx_bytes_per_second)
            if network is not None
            else None,
            tx_bytes_per_second=Decimal(network.tx_bytes_per_second)
            if network is not None
            else None,
        )
