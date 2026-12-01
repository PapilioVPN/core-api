"""Check the Node gRPC listener through its standard authenticated API."""

from grpc import StatusCode
from grpc.aio import AioRpcError
from grpc_health.v1.health_pb2 import HealthCheckRequest, HealthCheckResponse
from grpc_health.v1.health_pb2_grpc import HealthStub

from src.apps.network.nodes.registry.infra.grpc.channel import (
    MAX_RPC_SECONDS,
    NodeChannel,
)

from ...domain.enums.status import HealthStatus
from ...domain.models.check import HealthTarget

RPC_STATUS = {
    StatusCode.DEADLINE_EXCEEDED: HealthStatus.TIMEOUT,
    StatusCode.UNAVAILABLE: HealthStatus.UNAVAILABLE,
    StatusCode.UNAUTHENTICATED: HealthStatus.REJECTED,
    StatusCode.PERMISSION_DENIED: HealthStatus.REJECTED,
    StatusCode.UNIMPLEMENTED: HealthStatus.UNSUPPORTED,
}


class HealthGateway:
    def __init__(self, channels: NodeChannel) -> None:
        self.channels = channels

    async def check(self, target: HealthTarget) -> HealthStatus | None:
        """Check readiness once, or return None for an unusable stored key."""
        channel = await self.channels.open(
            address=target.address,
            port=target.port,
            ciphertext=target.ciphertext,
            ca_pem=target.ca_pem,
        )
        if channel is None:
            return None
        async with channel:
            check = HealthStub(channel).Check  # pyright: ignore[reportAttributeAccessIssue]
            try:
                reply: HealthCheckResponse = await check(
                    HealthCheckRequest(),
                    timeout=min(target.timeout, MAX_RPC_SECONDS),
                )
            except AioRpcError as error:
                status = RPC_STATUS.get(error.code(), HealthStatus.FAILED)
            else:
                status = (
                    HealthStatus.REACHABLE
                    if reply.status == HealthCheckResponse.SERVING
                    else HealthStatus.UNAVAILABLE
                )
        return status
