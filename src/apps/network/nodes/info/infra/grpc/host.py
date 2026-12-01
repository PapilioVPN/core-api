"""Read the versioned Node HostService over TLS."""

from google.protobuf.empty_pb2 import Empty
from grpc import StatusCode
from grpc.aio import AioRpcError
from papilio.utils.dates import utc_now

from src.apps.network.nodes.registry.domain.models.db import NodeModel
from src.apps.network.nodes.registry.infra.grpc.channel import (
    MAX_RPC_SECONDS,
    NodeChannel,
)

from ...domain.enums.status import InfoStatus
from ...domain.models.host import InfoResult
from .mappers import HostMapper
from .v1.host_pb2 import SystemSnapshot
from .v1.host_pb2_grpc import HostServiceStub

RPC_STATUS = {
    StatusCode.DEADLINE_EXCEEDED: InfoStatus.TIMEOUT,
    StatusCode.UNAVAILABLE: InfoStatus.UNAVAILABLE,
    StatusCode.UNAUTHENTICATED: InfoStatus.REJECTED,
    StatusCode.PERMISSION_DENIED: InfoStatus.REJECTED,
    StatusCode.UNIMPLEMENTED: InfoStatus.UNSUPPORTED,
}


class InfoGateway:
    def __init__(self, channels: NodeChannel) -> None:
        self.channels = channels

    async def read(self, node: NodeModel) -> InfoResult:
        """Request one snapshot and preserve remote failure as an outcome."""
        channel = await self.channels.open(
            address=node.address,
            port=node.port,
            ciphertext=node.api_key_ciphertext,
            ca_pem=node.ca_pem,
        )
        if channel is None:
            return InfoResult(InfoStatus.NO_KEY)

        async with channel:
            read = HostServiceStub(channel).GetSystemStats  # pyright: ignore[reportAttributeAccessIssue]
            try:
                reply: SystemSnapshot = await read(
                    Empty(), timeout=min(node.default_timeout, MAX_RPC_SECONDS)
                )
            except AioRpcError as error:
                result = InfoResult(
                    RPC_STATUS.get(error.code(), InfoStatus.FAILED)
                )
            else:
                result = InfoResult(
                    InfoStatus.OK, HostMapper.info(node.id, reply, utc_now())
                )
        return result
