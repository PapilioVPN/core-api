"""Live host data and native envelope for the administrator panel."""

from datetime import datetime
from http import HTTPStatus
from typing import Self

from papilio.api.responses.envelope import APIResponse
from papilio.errors.outputs import BaseErrorOut
from papilio.schemas.outputs import BaseOutput
from pydantic import Field

from ...domain.enums.status import InfoStatus
from ...domain.models.host import Cpu, InfoResult, Memory, Network, Storage

ERRORS = {
    InfoStatus.NO_KEY: (
        HTTPStatus.BAD_REQUEST,
        "Configure a usable Node API key.",
    ),
    InfoStatus.TIMEOUT: (HTTPStatus.GATEWAY_TIMEOUT, "Node did not respond."),
    InfoStatus.UNAVAILABLE: (
        HTTPStatus.SERVICE_UNAVAILABLE,
        "Node host information is unavailable.",
    ),
    InfoStatus.REJECTED: (
        HTTPStatus.BAD_GATEWAY,
        "Node rejected the request.",
    ),
    InfoStatus.UNSUPPORTED: (
        HTTPStatus.BAD_GATEWAY,
        "Node does not support host information.",
    ),
    InfoStatus.FAILED: (HTTPStatus.BAD_GATEWAY, "Node host request failed."),
}


class HostOutput(BaseOutput):
    node_id: int
    received_at: datetime
    uptime_seconds: int | None
    logical_cpu_count: int
    cpu: Cpu | None
    memory: Memory | None
    storage: Storage | None
    network: Network | None


class InfoResponse(APIResponse[HostOutput, None]):
    status_code: HTTPStatus = Field(default=HTTPStatus.OK, exclude=True)

    @classmethod
    def from_result(cls, result: InfoResult) -> Self:
        """Build the panel response from the live read's outcome."""
        if result.info is not None:
            return cls(success=True, data=HostOutput.from_obj(result.info))

        status_code, message = ERRORS[result.status]
        return cls(
            success=False,
            status_code=status_code,
            error=BaseErrorOut(
                message=message, message_code=result.status.value
            ),
        )
