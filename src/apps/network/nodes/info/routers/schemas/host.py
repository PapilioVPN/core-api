"""Live host data and native envelope for the administrator panel."""

from datetime import datetime
from http import HTTPStatus
from typing import Self

from papilio.api.responses.envelope import APIResponse
from papilio.errors.outputs import BaseErrorOut
from papilio.schemas.outputs import BaseOutput
from pydantic import Field

from ...domain.enums.status import INFO_MESSAGES, InfoStatus
from ...domain.models.host import Cpu, InfoResult, Memory, Network, Storage

HTTP_ERRORS = {
    InfoStatus.NO_KEY: HTTPStatus.BAD_REQUEST,
    InfoStatus.TIMEOUT: HTTPStatus.GATEWAY_TIMEOUT,
    InfoStatus.UNAVAILABLE: HTTPStatus.SERVICE_UNAVAILABLE,
    InfoStatus.REJECTED: HTTPStatus.BAD_GATEWAY,
    InfoStatus.UNSUPPORTED: HTTPStatus.BAD_GATEWAY,
    InfoStatus.FAILED: HTTPStatus.BAD_GATEWAY,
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
            response = cls(success=True, data=HostOutput.from_obj(result.info))
        else:
            response = cls(
                success=False,
                status_code=HTTP_ERRORS[result.status],
                error=BaseErrorOut(
                    message=INFO_MESSAGES[result.status],
                    message_code=result.status.value,
                ),
            )
        return response
