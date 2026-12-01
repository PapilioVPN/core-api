"""Check the Node gRPC listener through its standard authenticated API."""

from grpc import StatusCode, ssl_channel_credentials
from grpc.aio import AioRpcError
from grpc_health.v1.health_pb2 import HealthCheckRequest, HealthCheckResponse
from grpc_health.v1.health_pb2_grpc import HealthStub
from py_bridge.api.grpc.client import create_channel

from src.apps.network.nodes.registry.app.interfaces.credentials import (
    INodeKeyCipher,
)

from ...domain.enums.status import HealthStatus
from ...domain.models.check import HealthTarget

MAX_CHECK_SECONDS = 30
RPC_STATUS = {
    StatusCode.DEADLINE_EXCEEDED: HealthStatus.TIMEOUT,
    StatusCode.UNAVAILABLE: HealthStatus.UNAVAILABLE,
    StatusCode.UNAUTHENTICATED: HealthStatus.REJECTED,
    StatusCode.PERMISSION_DENIED: HealthStatus.REJECTED,
    StatusCode.UNIMPLEMENTED: HealthStatus.UNSUPPORTED,
}


class HealthGateway:
    def __init__(self, cipher: INodeKeyCipher) -> None:
        self.cipher = cipher

    async def check(self, target: HealthTarget) -> HealthStatus | None:
        """Check readiness once, or return None for an unusable stored key."""
        key = await self.cipher.open(target.ciphertext)
        if key is None:
            return None

        address = target.address
        host = f"[{address}]" if ":" in address else address
        credentials = ssl_channel_credentials(
            root_certificates=target.ca_pem.encode() if target.ca_pem else None
        )
        async with create_channel(
            f"{host}:{target.port}",
            api_key=key.get_secret_value(),
            credentials=credentials,
        ) as channel:
            check = HealthStub(channel).Check  # pyright: ignore[reportAttributeAccessIssue]
            try:
                reply: HealthCheckResponse = await check(
                    HealthCheckRequest(),
                    timeout=min(target.timeout, MAX_CHECK_SECONDS),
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
