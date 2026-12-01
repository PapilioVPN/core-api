"""Operate on instances through the pinned Xray gRPC service."""

from datetime import UTC

from grpc import StatusCode
from grpc.aio import AioRpcError
from papilio.utils.dates import utc_now

from src.apps.network.nodes.registry.domain.models.db import NodeModel
from src.apps.network.nodes.registry.infra.grpc.channel import (
    MAX_RPC_SECONDS,
    NodeChannel,
)

from ...domain.enums.start import StartReason, StartState
from ...domain.enums.status import InstanceState, ReadStatus
from ...domain.models.start import StartOutcome
from ...domain.models.status import InstanceStatus, StatusResult
from .v1 import instances_pb2
from .v1.instances_pb2_grpc import XrayInstancesServiceStub

RPC_ERRORS = {
    StatusCode.NOT_FOUND: ReadStatus.NOT_FOUND,
    StatusCode.DEADLINE_EXCEEDED: ReadStatus.TIMEOUT,
    StatusCode.UNAVAILABLE: ReadStatus.UNAVAILABLE,
    StatusCode.UNAUTHENTICATED: ReadStatus.REJECTED,
    StatusCode.PERMISSION_DENIED: ReadStatus.REJECTED,
    StatusCode.UNIMPLEMENTED: ReadStatus.UNSUPPORTED,
}

STATES = {
    instances_pb2.XRAY_INSTANCE_STATE_STOPPED: InstanceState.STOPPED,
    instances_pb2.XRAY_INSTANCE_STATE_STARTING: InstanceState.STARTING,
    instances_pb2.XRAY_INSTANCE_STATE_READY: InstanceState.READY,
    instances_pb2.XRAY_INSTANCE_STATE_STOPPING: InstanceState.STOPPING,
    instances_pb2.XRAY_INSTANCE_STATE_FAILED: InstanceState.FAILED,
}

START_ERRORS = {
    StatusCode.NOT_FOUND: StartOutcome(
        StartState.REJECTED, StartReason.INSTANCE_NOT_FOUND
    ),
    StatusCode.DEADLINE_EXCEEDED: StartOutcome(
        StartState.UNKNOWN, StartReason.TIMEOUT
    ),
    **dict.fromkeys(
        (
            StatusCode.INVALID_ARGUMENT,
            StatusCode.ABORTED,
            StatusCode.UNAUTHENTICATED,
            StatusCode.PERMISSION_DENIED,
            StatusCode.UNIMPLEMENTED,
        ),
        StartOutcome(StartState.REJECTED, StartReason.REJECTED),
    ),
}
UNCONFIRMED = StartOutcome(StartState.UNKNOWN, StartReason.UNCONFIRMED)
START_ACTIONS = {
    instances_pb2.XRAY_START_ACTION_STARTED,
    instances_pb2.XRAY_START_ACTION_HEARTBEAT,
    instances_pb2.XRAY_START_ACTION_RESTARTED,
    instances_pb2.XRAY_START_ACTION_RECOVERED,
    instances_pb2.XRAY_START_ACTION_LIVE_UPDATED,
    instances_pb2.XRAY_START_ACTION_RESTARTED_AFTER_LIVE_FAILURE,
}


class XrayGateway:
    def __init__(self, channels: NodeChannel) -> None:
        self.channels = channels

    async def status(self, node: NodeModel, instance_id: str) -> StatusResult:
        """Request a single status using the registered endpoint and TLS key.

        Args:
            node: Materialized registry endpoint and connection settings.
            instance_id: Exact Xray instance name on the selected node.

        Returns:
            A typed observation or a failure without upstream error details.
        """
        channel = await self.channels.open(
            address=node.address,
            port=node.port,
            ciphertext=node.api_key_ciphertext,
            ca_pem=node.ca_pem,
        )
        result = StatusResult(ReadStatus.NO_KEY)
        if channel is not None:
            async with channel:
                read = XrayInstancesServiceStub(channel).GetStatus  # pyright: ignore[reportAttributeAccessIssue]
                try:
                    reply: instances_pb2.XrayInstanceStatus = await read(
                        instances_pb2.XrayInstanceRequest(id=instance_id),
                        timeout=min(node.default_timeout, MAX_RPC_SECONDS),
                    )
                except AioRpcError as error:
                    result = StatusResult(
                        RPC_ERRORS.get(error.code(), ReadStatus.FAILED)
                    )
                else:
                    if reply.id == instance_id:
                        instance = InstanceStatus(
                            node_id=node.id,
                            instance_id=reply.id,
                            state=STATES.get(
                                reply.state, InstanceState.UNKNOWN
                            ),
                            received_at=utc_now(),
                            node_version=reply.node_version or None,
                            xray_version=reply.xray_version or None,
                            keep_alive_expires_at=(
                                reply.keep_alive_expires_at.ToDatetime(UTC)
                                if reply.HasField("keep_alive_expires_at")
                                else None
                            ),
                            applied_config_sha256=(
                                reply.applied_config_sha256
                                if reply.HasField("applied_config_sha256")
                                else None
                            ),
                        )
                        result = StatusResult(ReadStatus.OK, instance)
                    else:
                        result = StatusResult(ReadStatus.FAILED)
        return result

    async def start(self, node: NodeModel, instance_id: str) -> StartOutcome:
        """Start the selected instance with the local Node configuration.

        Args:
            node: Materialized and validated registry target.
            instance_id: Exact Xray instance name on the selected node.

        Returns:
            Confirmed readiness, a definite rejection or an unknown outcome.
        """
        channel = await self.channels.open(
            address=node.address,
            port=node.port,
            ciphertext=node.api_key_ciphertext,
            ca_pem=node.ca_pem,
        )
        result = StartOutcome(StartState.REJECTED, StartReason.NO_KEY)
        if channel is not None:
            async with channel:
                start = XrayInstancesServiceStub(channel).Start  # pyright: ignore[reportAttributeAccessIssue]
                try:
                    reply: instances_pb2.XrayInstanceStatus = await start(
                        instances_pb2.XrayInstanceRequest(id=instance_id),
                        timeout=min(node.default_timeout, MAX_RPC_SECONDS),
                    )
                except AioRpcError as error:
                    result = START_ERRORS.get(error.code(), UNCONFIRMED)
                else:
                    result = UNCONFIRMED
                    if (
                        reply.id == instance_id
                        and reply.state
                        == instances_pb2.XRAY_INSTANCE_STATE_READY
                        and reply.start_action in START_ACTIONS
                    ):
                        result = StartOutcome(
                            StartState.READY,
                            applied_config_sha256=reply.applied_config_sha256
                            or None,
                        )
        return result
